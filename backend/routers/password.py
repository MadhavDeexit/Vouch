import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

import models
import schemas
from activity import log_event
from database import get_db
from mailer import send_reset_email
from security import hash_password

router = APIRouter(prefix="/auth", tags=["auth"])
Reset = models.PasswordReset


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


@router.post("/forgot-password")
def forgot_password(
    payload: schemas.ForgotPassword,
    background: BackgroundTasks,
    db: Session = Depends(get_db),
):
    email = payload.email.lower()
    now = datetime.now(timezone.utc)
    user = db.scalar(select(models.User).where(models.User.email == email))
    if user:
        recent = db.scalar(
            select(func.count()).select_from(Reset)
            .where(Reset.user_id == user.id, Reset.expires_at > now)
        )
        if recent < 3:  # type: ignore # type: ignore # don't let anyone flood an inbox
            token = secrets.token_urlsafe(32)
            db.add(Reset(user_id=user.id, token_hash=_hash(token),
                         expires_at=now + timedelta(minutes=15)))
            log_event(db, "password.reset_requested", actor=user)
            db.commit()
            background.add_task(send_reset_email, email, token)
    # Same answer whether or not the account exists.
    return {"message": "If that email is registered, a reset message has been sent."}


@router.post("/reset-password")
def reset_password(payload: schemas.ResetPassword, db: Session = Depends(get_db)):
    now = datetime.now(timezone.utc)
    row = db.scalar(
        select(Reset)
        .where(Reset.token_hash == _hash(payload.token),
               Reset.used_at.is_(None), Reset.expires_at > now)
        .with_for_update()
    )
    if row is None:
        raise HTTPException(400, "Invalid or expired token")
    user = db.get(models.User, row.user_id)
    user.password_hash = hash_password(payload.new_password) # type: ignore
    user.password_changed_at = now # type: ignore
    db.execute(
        update(Reset)
        .where(Reset.user_id == user.id, Reset.used_at.is_(None)) # type: ignore
        .values(used_at=now)
    )
    log_event(db, "password.reset", actor=user)
    db.commit()
    return {"message": "Password updated. Please log in again."}