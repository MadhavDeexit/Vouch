import hashlib
import json
from datetime import datetime, timezone, timedelta

from sqlalchemy import select, text, func

import models

GENESIS = "0" * 64  # "previous hash" for the very first entry


def compute_hash(entry: models.AuditLog) -> str:
    payload = json.dumps(
        {
            "actor_id": entry.actor_id,
            "actor_email": entry.actor_email,
            "action": entry.action,
            "entity_type": entry.entity_type,
            "entity_id": entry.entity_id,
            "details": entry.details,
            "ip_address": entry.ip_address,
            "created_at": entry.created_at.astimezone(timezone.utc).isoformat(),
            "prev_hash": entry.prev_hash,
        },
        sort_keys=True,
    )
    return hashlib.sha256(payload.encode()).hexdigest()


def log_event(db, action, *, actor=None, actor_email=None, entity_type=None,
              entity_id=None, details=None, request=None):
    # One writer at a time, so two entries never chain to the same parent.
    db.execute(text("SELECT pg_advisory_xact_lock(727001)"))
    previous = db.scalar(
        select(models.AuditLog.hash).order_by(models.AuditLog.id.desc()).limit(1)
    )
    entry = models.AuditLog(
        actor_id=actor.id if actor else None,
        actor_email=actor.email if actor else actor_email,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        details=details,
        ip_address=request.client.host if request and request.client else None,
        created_at=datetime.now(timezone.utc),
        prev_hash=previous or GENESIS,
    )
    entry.hash = compute_hash(entry)
    db.add(entry)
    db.flush()


MAX_FAILURES = 5
LOCK_MINUTES = 15


def lock_log(db):
    """Make login checks run one at a time, so parallel guesses can't slip through."""
    db.execute(text("SELECT pg_advisory_xact_lock(727001)"))


def recent_failures(db, email: str) -> int:
    log = models.AuditLog
    since = datetime.now(timezone.utc) - timedelta(minutes=LOCK_MINUTES)
    last_success = db.scalar(
        select(func.max(log.id)).where(
            log.actor_email == email, log.action == "login.success"
        )
    ) or 0
    return db.scalar(
        select(func.count()).select_from(log).where(
            log.actor_email == email,
            log.action.in_(["login.failed", "mfa.failed"]),
            log.created_at >= since,
            log.id > last_success,
        )
    )