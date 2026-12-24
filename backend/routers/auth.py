from pyotp.totp import TOTP
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.orm import Session

import mfa
import models
import schemas
from activity import MAX_FAILURES, lock_log, log_event, recent_failures
from database import get_db
from security import (
    DUMMY_HASH,
    create_access_token,
    create_token,
    decode_token,
    get_current_user,
    verify_password,
)

router = APIRouter(prefix="/auth", tags=["auth"])


def check_lockout(db: Session, email: str, request: Request):
    lock_log(db)
    if recent_failures(db, email) >= MAX_FAILURES:
        log_event(db, "login.blocked", actor_email=email, request=request)
        db.commit()
        raise HTTPException(429, "Too many failed attempts. Try again later.")


@router.post("/login", response_model=schemas.LoginOut)
def login(
    request: Request,
    form: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    email = form.username.lower()[:320]
    check_lockout(db, email, request)
    user = db.scalar(select(models.User).where(models.User.email == email))
    hash_to_check = user.password_hash if user else DUMMY_HASH
    password_ok = verify_password(form.password, hash_to_check)
    if user is None or not password_ok:
        log_event(db, "login.failed", actor_email=email, request=request)
        db.commit()
        raise HTTPException(401, "Incorrect email or password")

    if user.mfa_enabled:
        log_event(db, "login.password_ok", actor=user, request=request)
        db.commit()
        return {"mfa_required": True, "mfa_token": create_token(user.id, "mfa", 5)}

    log_event(db, "login.success", actor=user, request=request)
    db.commit()
    return {"access_token": create_access_token(user.id)}


@router.post("/mfa/verify", response_model=schemas.Token)
def mfa_verify(
    payload: schemas.MfaVerify, request: Request, db: Session = Depends(get_db)
):
    user = db.get(models.User, decode_token(payload.mfa_token, "mfa"))
    if user is None or not user.mfa_enabled:
        raise HTTPException(401, "Invalid request")
    check_lockout(db, user.email, request)
    db.refresh(user)
    if not (mfa.verify_totp(user, payload.code)
            or mfa.use_backup_code(db, user, payload.code)):
        log_event(db, "mfa.failed", actor=user, request=request)
        db.commit()
        raise HTTPException(401, "Incorrect code")
    log_event(db, "login.success", actor=user, request=request)
    db.commit()
    return {"access_token": create_access_token(user.id), "token_type": "bearer"}


@router.post("/mfa/setup", response_model=schemas.MfaSetupOut)
def mfa_setup(
    payload: schemas.PasswordConfirm,
    request: Request,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    if user.mfa_enabled:
        raise HTTPException(409, "MFA is already enabled")
    check_lockout(db, user.email, request)
    if not verify_password(payload.password, user.password_hash):
        log_event(db, "login.failed", actor=user, request=request)
        db.commit()
        raise HTTPException(403, "Incorrect password")
    secret = mfa.new_secret(user)
    db.commit()
    uri = TOTP(secret).provisioning_uri(name=user.email, issuer_name="Vouch") # type: ignore
    return {"secret": secret, "otpauth_uri": uri}


@router.post("/mfa/enable", response_model=schemas.BackupCodesOut)
def mfa_enable(
    payload: schemas.CodeIn,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    if user.mfa_enabled or not user.mfa_secret:
        raise HTTPException(409, "Run setup first, or MFA is already enabled")
    if not mfa.verify_totp(user, payload.code):
        raise HTTPException(400, "Incorrect code")
    user.mfa_enabled = True
    codes = mfa.create_backup_codes(db, user)
    log_event(db, "mfa.enabled", actor=user)
    db.commit()
    return {"backup_codes": codes}


@router.get("/me", response_model=schemas.UserOut)
def read_me(current_user: models.User = Depends(get_current_user)):
    return current_user