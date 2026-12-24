import hashlib
import hmac
import secrets
import time
from datetime import datetime, timezone

import pyotp
from pyotp.totp import TOTP
from cryptography.fernet import Fernet
from sqlalchemy import delete, select

import models
from config import MFA_KEY

fernet = Fernet(MFA_KEY.encode())


def new_secret(user: models.User) -> str:
    secret = pyotp.random_base32()
    user.mfa_secret = fernet.encrypt(secret.encode()).decode()
    user.mfa_last_step = None
    return secret


def verify_totp(user: models.User, code: str) -> bool:
    if user.mfa_secret is None:  # MFA was never set up
        return False
    totp = TOTP(fernet.decrypt(user.mfa_secret.encode()).decode())
    current = int(time.time()) // 30
    for step in (current - 1, current, current + 1):  # allow small clock drift
        if hmac.compare_digest(totp.at(step * 30).encode(), code.encode()):
            if user.mfa_last_step is not None and step <= user.mfa_last_step:
                return False  # this code was already used
            user.mfa_last_step = step
            return True
    return False


def _hash(code: str) -> str:
    return hashlib.sha256(code.strip().lower().encode()).hexdigest()


def create_backup_codes(db, user: models.User) -> list[str]:
    db.execute(delete(models.BackupCode).where(models.BackupCode.user_id == user.id))
    codes = [secrets.token_hex(8) for _ in range(8)]
    db.add_all([models.BackupCode(user_id=user.id, code_hash=_hash(c)) for c in codes])
    return codes


def use_backup_code(db, user: models.User, code: str) -> bool:
    row = db.scalar(
        select(models.BackupCode).where(
            models.BackupCode.user_id == user.id,
            models.BackupCode.code_hash == _hash(code),
            models.BackupCode.used_at.is_(None),
        )
    )
    if row is None:
        return False
    row.used_at = datetime.now(timezone.utc)
    return True