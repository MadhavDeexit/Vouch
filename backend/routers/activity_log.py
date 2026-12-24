from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

import models
import schemas
from activity import GENESIS, compute_hash
from database import get_db
from security import require_role

router = APIRouter(
    prefix="/activity",
    tags=["activity"],
    dependencies=[Depends(require_role("admin"))],
)


@router.get("", response_model=list[schemas.LogOut])
def list_log(
    limit: int = Query(50, ge=1, le=200),
    action: str | None = None,
    db: Session = Depends(get_db),
):
    stmt = select(models.AuditLog).order_by(models.AuditLog.id.desc()).limit(limit)
    if action:
        stmt = stmt.where(models.AuditLog.action == action)
    return db.scalars(stmt).all()


@router.get("/verify", response_model=schemas.ChainStatus)
def verify_chain(db: Session = Depends(get_db)):
    previous = GENESIS
    checked = 0
    for entry in db.scalars(select(models.AuditLog).order_by(models.AuditLog.id)):
        if entry.prev_hash != previous or compute_hash(entry) != entry.hash:
            return {"ok": False, "checked": checked, "broken_at_id": entry.id}
        previous = entry.hash
        checked += 1
    return {"ok": True, "checked": checked, "broken_at_id": None}