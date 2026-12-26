import hashlib
import logging
from pathlib import PurePath
from urllib.parse import quote
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, Query, Response
from sqlalchemy import select, delete
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from .config import settings
from .db import get_db
from .models import Document, Chunk, User, ObjectDeletion, uid
from .parsing import validate_file, DocumentError
from .schemas import Visibility
from .security import current_user, document_filter, get_document, audit, rate_limit
from .storage import storage
from .cleanup import cleanup_one
from .document_service import scrub_dependent_answers
from fastapi.responses import JSONResponse

router = APIRouter(prefix='/documents',tags=['documents'])
log = logging.getLogger(__name__)


def public_document(doc):
    return {k:getattr(doc,k) for k in ('id','name','size_bytes','visibility','status','error','processing_ms','owner_id','created_at')}


@router.get('')
def list_documents(offset: int = Query(0,ge=0), limit: int = Query(100,ge=1,le=100),user: User = Depends(current_user),db: Session = Depends(get_db)):
    rows = db.scalars(select(Document).where(document_filter(user)).order_by(Document.created_at.desc(),Document.id).offset(offset).limit(limit))
    return [public_document(row) for row in rows]


@router.post('',status_code=202)
def upload(file: UploadFile = File(...),visibility: Visibility = Form('organization'),user: User = Depends(current_user),db: Session = Depends(get_db)):
    rate_limit('upload:'+user.id,10)
    rate_limit('upload-org:'+user.organization_id,settings().organization_upload_limit)
    name = PurePath((file.filename or '').replace('\\','/')).name[:255]
    if not name or any(ord(c)<32 for c in name): raise HTTPException(400,'Invalid filename')
    extension = PurePath(name).suffix.lower()
    limit = settings().max_upload_mb*1024*1024
    data = file.file.read(limit+1)
    if len(data)>limit: raise HTTPException(413,'File exceeds upload size limit')
    try: validate_file(extension,data)
    except DocumentError as exc: raise HTTPException(400,str(exc))
    checksum = hashlib.sha256(data).hexdigest()
    if db.scalar(select(Document.id).where(Document.organization_id==user.organization_id,Document.owner_id==user.id,Document.checksum==checksum)):
        raise HTTPException(409,'You already uploaded this document')
    doc = Document(id=uid(),organization_id=user.organization_id,owner_id=user.id,name=name,extension=extension,checksum=checksum,storage_key=f'{user.organization_id}/{uid()}',size_bytes=len(data),visibility=visibility)
    store = storage()
    try:
        store.put(doc.storage_key,data)
        db.add(doc); db.flush(); audit(db,user,'document.upload',doc.id); db.commit()
    except IntegrityError:
        db.rollback(); store.delete(doc.storage_key); raise HTTPException(409,'Duplicate document')
    except Exception:
        db.rollback()
        try: store.delete(doc.storage_key)
        except Exception: log.error('Upload cleanup failed')
        raise HTTPException(503,'Document storage unavailable')
    return public_document(doc)


@router.get('/{document_id}')
def status(document_id: str,user: User = Depends(current_user),db: Session = Depends(get_db)):
    return public_document(get_document(db,user,document_id))


@router.get('/{document_id}/download')
def download(document_id: str,user: User = Depends(current_user),db: Session = Depends(get_db)):
    rate_limit('download:'+user.id,60)
    doc = get_document(db,user,document_id)
    try: content = storage().get(doc.storage_key)
    except Exception: raise HTTPException(503,'Document unavailable')
    return Response(content,media_type='application/octet-stream',headers={'Content-Disposition':f"attachment; filename*=UTF-8''{quote(doc.name,safe='')}",'X-Content-Type-Options':'nosniff','Cache-Control':'no-store'})


@router.get('/{document_id}/passages/{chunk_id}')
def passage(document_id: str,chunk_id: str,user: User=Depends(current_user),db: Session=Depends(get_db)):
    rate_limit('passage:'+user.id,120)
    row=db.execute(select(Chunk,Document).join(Document,(Chunk.document_id==Document.id)&(Chunk.organization_id==Document.organization_id)).where(Document.id==document_id,Chunk.id==chunk_id,Chunk.organization_id==user.organization_id,document_filter(user),Document.status=='indexed')).first()
    if not row: raise HTTPException(404,'Passage not found')
    chunk,doc=row
    return {'id':chunk.id,'document_id':doc.id,'document_name':doc.name,'locator':chunk.locator,'excerpt':chunk.content}


@router.post('/{document_id}/reindex', status_code=202)
def reindex(document_id: str,user: User = Depends(current_user),db: Session = Depends(get_db)):
    doc=get_document(db,user,document_id,write=True)
    doc=db.scalar(select(Document).where(Document.id==doc.id).with_for_update())
    if not doc: raise HTTPException(404,'Document not found')
    if doc.status=='processing': raise HTTPException(409,'Document is already processing')
    scrub_dependent_answers(db,doc)
    db.execute(delete(Chunk).where(Chunk.document_id==doc.id)); doc.status='uploaded'; doc.error=None; doc.claim_id=None; doc.claimed_at=None
    audit(db,user,'document.reindex',doc.id); db.commit()
    return public_document(doc)


@router.delete('/{document_id}',status_code=204,responses={202:{'description':'Access revoked; original object cleanup queued'}})
def remove(document_id: str,user: User = Depends(current_user),db: Session = Depends(get_db)):
    doc=get_document(db,user,document_id,write=True)
    doc=db.scalar(select(Document).where(Document.id==doc.id).with_for_update())
    if not doc: raise HTTPException(404,'Document not found')
    key=doc.storage_key; audit(db,user,'document.delete',doc.id)
    # Revoke every reference before deleting bytes; storage failure does not restore access.
    scrub_dependent_answers(db,doc)
    job=ObjectDeletion(storage_key=key); db.add(job); db.flush(); job_id=job.id
    db.delete(doc); db.commit()
    try:
        if cleanup_one(job_id): return Response(status_code=204)
    except Exception: log.error('Object cleanup attempt failed')
    return JSONResponse(status_code=202,content={'status':'cleanup_pending','detail':'Document access revoked; private object deletion queued'})
