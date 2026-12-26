"""Durable, idempotent object removal. DB references are already revoked."""
from datetime import timedelta
from sqlalchemy import select
from .db import SessionLocal
from .models import ObjectDeletion, now
from .storage import storage


def cleanup_one(deletion_id=None):
    with SessionLocal() as db:
        statement=select(ObjectDeletion).where(ObjectDeletion.next_attempt_at<=now()).order_by(ObjectDeletion.created_at).limit(1).with_for_update(skip_locked=True)
        if deletion_id: statement=statement.where(ObjectDeletion.id==deletion_id)
        row=db.scalar(statement)
        if row is None:
            # If another worker is holding the job, do not claim deletion succeeded.
            return deletion_id is not None and db.get(ObjectDeletion,deletion_id) is None
        try:
            storage().delete(row.storage_key)
        except Exception:
            row.attempts+=1
            row.next_attempt_at=now()+timedelta(seconds=min(3600,2**min(row.attempts,12)))
            db.commit(); return False
        db.delete(row); db.commit(); return True
