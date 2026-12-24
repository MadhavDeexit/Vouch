from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.orm import Session
from activity import log_event

import models
import schemas
from database import get_db
from security import (
    DUMMY_HASH,
    create_access_token,
    get_current_user,
    verify_password,
)

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=schemas.Token)
def login(
    request: Request,
    form: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    email = form.username.lower()
    user = db.scalar(select(models.User).where(models.User.email == email))
    hash_to_check = user.password_hash if user else DUMMY_HASH
    password_ok = verify_password(form.password, hash_to_check)
    if user is None or not password_ok:
        log_event(db, "login.failed", actor_email=email[:320], request=request)
        db.commit()
        raise HTTPException(status_code=401, detail="Incorrect email or password")
    log_event(db, "login.success", actor=user, request=request)
    db.commit()
    return {"access_token": create_access_token(user.id), "token_type": "bearer"}


@router.get("/me", response_model=schemas.UserOut)
def read_me(current_user: models.User = Depends(get_current_user)):
    return current_user