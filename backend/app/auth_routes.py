import hashlib
import secrets
from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException, Request, Query
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from .db import get_db
from .models import User, Organization, Invitation, now
from .schemas import Register, Login, Invite, UserUpdate, OrgUpdate
from .security import hash_password, verify_password, token_for, current_user, admin, audit, rate_limit

router = APIRouter()
DUMMY_HASH = hash_password(secrets.token_hex(24))


def public_user(user):
    return {'id':user.id,'name':user.name,'email':user.email,'role':user.role,'active':user.active,'organization_id':user.organization_id}


@router.post('/auth/register', status_code=201)
def register(body: Register, request: Request, db: Session = Depends(get_db)):
    rate_limit('register:' + (request.client.host if request.client else 'unknown'), 8)
    email = body.email.lower()
    if db.scalar(select(User.id).where(User.email == email)):
        raise HTTPException(409,'Unable to register this email')
    if body.invitation_token:
        digest = hashlib.sha256(body.invitation_token.encode()).hexdigest()
        invite = db.scalar(select(Invitation).where(Invitation.token_hash == digest).with_for_update())
        if not invite or invite.used or invite.expires_at < now() or invite.email != email:
            raise HTTPException(400,'Invalid, expired or used invitation')
        invite.used = True
        org_id, role = invite.organization_id, invite.role
    else:
        org = Organization(name=body.organization_name)
        db.add(org); db.flush()
        org_id, role = org.id, 'admin'
    user = User(organization_id=org_id,email=email,name=body.name,password_hash=hash_password(body.password),role=role)
    db.add(user)
    try:
        db.flush(); audit(db,user,'register',user.id); db.commit()
    except IntegrityError:
        db.rollback(); raise HTTPException(409,'Unable to register this email')
    return {'access_token':token_for(user),'token_type':'bearer','user':public_user(user)}


@router.post('/auth/login')
def login(body: Login, request: Request, db: Session = Depends(get_db)):
    rate_limit('login:' + (request.client.host if request.client else 'unknown'), 12)
    user = db.scalar(select(User).where(User.email == body.email.lower()))
    valid = verify_password(body.password,user.password_hash if user else DUMMY_HASH)
    if not user or not user.active or not valid:
        raise HTTPException(401,'Invalid email or password')
    audit(db,user,'login',user.id); db.commit()
    return {'access_token':token_for(user),'token_type':'bearer','user':public_user(user)}


@router.get('/auth/me')
def me(user: User = Depends(current_user)):
    return public_user(user)


@router.get('/organization')
def organization(user: User = Depends(current_user), db: Session = Depends(get_db)):
    org = db.get(Organization,user.organization_id)
    return {'id':org.id,'name':org.name}


@router.patch('/organization')
def rename_org(body: OrgUpdate,user: User = Depends(admin),db: Session = Depends(get_db)):
    org = db.get(Organization,user.organization_id); org.name = body.name
    audit(db,user,'organization.rename',org.id); db.commit()
    return {'id':org.id,'name':org.name}


@router.get('/users')
def users(offset: int = Query(0,ge=0),limit: int = Query(100,ge=1,le=100),user: User = Depends(admin),db: Session = Depends(get_db)):
    return [public_user(row) for row in db.scalars(select(User).where(User.organization_id == user.organization_id).order_by(User.created_at,User.id).offset(offset).limit(limit))]


@router.post('/users/invite', status_code=201)
def invite(body: Invite,user: User = Depends(admin),db: Session = Depends(get_db)):
    rate_limit('invite:'+user.id,10)
    email = body.email.lower()
    if db.scalar(select(User.id).where(User.organization_id == user.organization_id,User.email == email)):
        raise HTTPException(409,'User already registered in this organization')
    token = secrets.token_urlsafe(32)
    row = Invitation(organization_id=user.organization_id,email=email,role=body.role,token_hash=hashlib.sha256(token.encode()).hexdigest(),expires_at=now()+timedelta(days=2))
    db.add(row); db.flush(); audit(db,user,'user.invite',row.id); db.commit()
    return {'invitation_token':token,'expires_at':row.expires_at}


@router.patch('/users/{user_id}')
def update_user(user_id: str,body: UserUpdate,user: User = Depends(admin),db: Session = Depends(get_db)):
    target = db.scalar(select(User).where(User.id == user_id,User.organization_id == user.organization_id))
    if not target: raise HTTPException(404,'User not found')
    if target.id == user.id: raise HTTPException(400,'You cannot change your own role or status')
    if body.role is not None: target.role = body.role
    if body.active is not None: target.active = body.active
    audit(db,user,'user.update',target.id); db.commit()
    return public_user(target)
