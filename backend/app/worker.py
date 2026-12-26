"""Durable DB-backed worker; run python -m app.worker."""
import logging
import time
import hashlib
from datetime import timedelta
from sqlalchemy import select, or_, and_, delete
from .config import settings
from .db import SessionLocal
from .models import Document, Chunk, User, uid, now
from .parsing import extract, chunk_sections, DocumentError
from .providers import provider
from .metrics import record_provider
from .storage import storage
from .cleanup import cleanup_one
from .logging_config import configure_logging, log_event

log = logging.getLogger(__name__)


def claim():
    with SessionLocal() as db:
        cutoff = now()-timedelta(minutes=30)
        doc = db.scalar(select(Document).where(or_(Document.status=='uploaded',and_(Document.status=='processing',Document.claimed_at<cutoff))).order_by(Document.created_at).limit(1).with_for_update(skip_locked=True))
        if not doc: return None
        doc.status='processing'; doc.claim_id=uid(); doc.claimed_at=now(); doc.error=None
        db.commit()
        return doc


def process(doc):
    start=time.perf_counter(); config=settings(); results=[]; chunks=[]; error=None; ai=None
    try:
        raw=storage().get(doc.storage_key)
        if hashlib.sha256(raw).hexdigest()!=doc.checksum: raise DocumentError('Stored document checksum verification failed')
        sections=extract(doc.extension,raw,config.max_document_chars)
        sections=chunk_sections(sections,config.chunk_size,config.chunk_overlap)
        if len(sections)>2000: raise DocumentError('Too many document chunks')
        ai=provider()
        model_version=None
        for index in range(0,len(sections),64):
            batch=sections[index:index+64]
            result=None
            try:
                result=ai.embed([f'{section.locator}\n{section.content}' for section in batch])
                results.append((result,True))
            except Exception:
                results.append((None,False)); raise
            if model_version is not None and result.model!=model_version: raise DocumentError('Embedding model changed during indexing; re-index the document')
            model_version=result.model
            for section,vector in zip(batch,result.value):
                chunks.append(Chunk(document_id=doc.id,organization_id=doc.organization_id,locator=section.locator,content=section.content,embedding=vector,embedding_model=result.model))
    except DocumentError as exc: error=str(exc)
    except Exception:
        error='Document processing failed; check format and AI provider configuration, then retry.'
    finally:
        if ai is not None and callable(getattr(ai,'close',None)):
            try: ai.close()
            except Exception: pass
    with SessionLocal() as db:
        owner=db.get(User,doc.owner_id)
        if owner:
            for result,success in results: record_provider(db,owner,'ingest',result,config.embedding_model,success)
        current=db.scalar(select(Document).where(Document.id==doc.id).with_for_update())
        # A reclaimed/deleted job cannot publish stale chunks.
        if current and current.claim_id==doc.claim_id:
            db.execute(delete(Chunk).where(Chunk.document_id==doc.id))
            if not error: db.add_all(chunks)
            current.status='failed' if error else 'indexed'; current.error=error
            current.processing_ms=(time.perf_counter()-start)*1000; current.claim_id=None; current.claimed_at=None
        db.commit()
    log_event('document_processing',outcome='failed' if error else 'finished',duration_ms=round((time.perf_counter()-start)*1000,2))


def main():
    configure_logging()
    while True:
        try:
            cleanup_one()
            doc=claim()
            if doc: process(doc)
            else: time.sleep(2)
        except Exception:
            log_event('worker_operation_failed',level=logging.ERROR); time.sleep(5)


if __name__=='__main__': main()
