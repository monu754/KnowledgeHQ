import hashlib
import time
from datetime import timedelta
import jwt
from argon2 import PasswordHasher, exceptions
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy import and_, or_, select, delete
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session
from .config import settings
from .db import get_db, SessionLocal
from .models import User, Document, RateLimit, AuditEvent, now

hasher = PasswordHasher(time_cost=3, memory_cost=65536, parallelism=2)
bearer = HTTPBearer(auto_error=False)


def hash_password(password: str) -> str:
    return hasher.hash(password)


def verify_password(password: str, hashed: str) -> bool:
    try:
        return hasher.verify(hashed, password)
    except (exceptions.VerificationError, exceptions.InvalidHashError):
        return False


def token_for(user: User) -> str:
    return jwt.encode({'sub':user.id,'iat':now(),'exp':now()+timedelta(minutes=settings().jwt_expiry_minutes),'iss':'enterprise-knowledge','aud':'knowledge-api'}, settings().jwt_secret, algorithm='HS256')


def current_user(credentials: HTTPAuthorizationCredentials | None = Depends(bearer), db: Session = Depends(get_db)) -> User:
    error = HTTPException(401, 'Invalid or expired session', headers={'WWW-Authenticate':'Bearer'})
    if credentials is None: raise error
    try:
        claims = jwt.decode(credentials.credentials, settings().jwt_secret, algorithms=['HS256'], audience='knowledge-api', issuer='enterprise-knowledge', options={'require':['sub','exp','iat']})
        user = db.get(User, claims['sub'])
    except jwt.InvalidTokenError:
        raise error
    if not user or not user.active:
        raise error
    return user


def admin(user: User = Depends(current_user)) -> User:
    if user.role != 'admin':
        raise HTTPException(403, 'Administrator access required')
    return user


def document_filter(user: User):
    allowed = [Document.visibility == 'organization', Document.owner_id == user.id]
    if user.role in ('admin','manager'):
        allowed.append(Document.visibility == 'management')
    if user.role == 'admin':
        allowed.append(Document.visibility == 'private')
    return and_(Document.organization_id == user.organization_id, or_(*allowed))


def get_document(db: Session, user: User, document_id: str, write=False):
    doc = db.scalar(select(Document).where(Document.id == document_id, document_filter(user)))
    if not doc or (write and user.role != 'admin' and doc.owner_id != user.id):
        raise HTTPException(404, 'Document not found')
    return doc


def rate_limit(identity: str, limit: int = 30):
    key = hashlib.sha256(identity.encode()).hexdigest()
    window_start = int(time.time()) // 60
    with SessionLocal() as db:
        stmt = insert(RateLimit).values(key=key, window_start=window_start, count=1)
        stmt = stmt.on_conflict_do_update(index_elements=['key','window_start'], set_={'count':RateLimit.count+1}).returning(RateLimit.count)
        count = db.scalar(stmt)
        db.execute(delete(RateLimit).where(RateLimit.window_start < window_start-60))
        db.commit()
    if count > limit:
        raise HTTPException(429, 'Too many requests; try again shortly', headers={'Retry-After':'60'})


def audit(db: Session, user: User, action: str, target_id: str):
    db.add(AuditEvent(organization_id=user.organization_id, actor_id=user.id, action=action, target_id=target_id))
