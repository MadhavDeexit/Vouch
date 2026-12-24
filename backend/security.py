from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pwdlib import PasswordHash
from sqlalchemy.orm import Session

import models
from config import ACCESS_TOKEN_MINUTES, JWT_SECRET
from database import get_db

ALGORITHM = "HS256"
password_hasher = PasswordHash.recommended()
bearer_scheme = HTTPBearer(auto_error=False)

# Checked when an email doesn't exist, so login takes similar time either way.
DUMMY_HASH = password_hasher.hash("not-a-real-password")


def hash_password(password: str) -> str:
    return password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    return password_hasher.verify(password, password_hash)


def create_token(user_id: int, token_type: str, minutes: int) -> str:
    expires = datetime.now(timezone.utc) + timedelta(minutes=minutes)
    payload = {"sub": str(user_id), "typ": token_type, "exp": expires,
               "iat": datetime.now(timezone.utc).timestamp()}
    return jwt.encode(payload, JWT_SECRET, algorithm=ALGORITHM)


def create_access_token(user_id: int) -> str:
    return create_token(user_id, "access", ACCESS_TOKEN_MINUTES)


def unauthorized() -> HTTPException:
    return HTTPException(
        status_code=401,
        detail="Invalid or expired token",
        headers={"WWW-Authenticate": "Bearer"},
    )


def user_from_token(db: Session, token: str, expected_type: str) -> models.User:
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[ALGORITHM])
        if payload["typ"] != expected_type:
            raise unauthorized()
        user = db.get(models.User, int(payload["sub"]))
        issued = float(payload["iat"])
    except (jwt.InvalidTokenError, KeyError, ValueError):
        raise unauthorized()
    if user is None:
        raise unauthorized()
    changed = user.password_changed_at
    if changed and issued < changed.timestamp():
        raise unauthorized()  # issued before the password changed
    return user


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> models.User:
    if credentials is None:
        raise unauthorized()
    return user_from_token(db, credentials.credentials, "access")

def require_role(*roles: str):
    """Use as a dependency: Depends(require_role("admin"))."""

    def checker(user: models.User = Depends(get_current_user)) -> models.User:
        if user.role not in roles:
            raise HTTPException(
                status_code=403, detail="You do not have permission to do this"
            )
        return user

    return checker


def can_view_request(user: models.User, req: models.EvidenceRequest) -> bool:
    return user.role == "admin" or user.id in (req.owner_id, req.reviewer_id)


def get_visible_request_or_404(
    db: Session, request_id: int, user: models.User
) -> models.EvidenceRequest:
    req = db.get(models.EvidenceRequest, request_id)
    if req is None or not can_view_request(user, req):
        # 404 for both cases, so we never reveal that someone else's request exists
        raise HTTPException(status_code=404, detail="Request not found")
    return req