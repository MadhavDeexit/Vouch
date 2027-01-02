from datetime import date, datetime, timedelta, timezone

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

import models
from activity import log_event
from database import get_db
from routers import evidence_files
from routers.audits import get_audit_or_404
from security import require_role

router = APIRouter(prefix="/audits/{audit_id}/retention", tags=["retention"])
admin_only = require_role("admin")


class RetentionIn(BaseModel):
    days: int = Field(ge=30, le=3650)


def expired_files(db: Session, audit: models.Audit):
    """Files are expired once the audit has ended and the retention period has passed."""
    if audit.end_date is None:
        return []
    if date.today() <= audit.end_date + timedelta(days=audit.retention_days):
        return []
    File, Request, Control = models.EvidenceFile, models.EvidenceRequest, models.Control
    return db.scalars(
        select(File)
        .join(Request, File.request_id == Request.id)
        .join(Control, Request.control_id == Control.id)
        .where(Control.audit_id == audit.id, File.purged_at.is_(None))
    ).all()


@router.get("")
def view(audit_id: int, db: Session = Depends(get_db),
         _admin: models.User = Depends(admin_only)):
    audit = get_audit_or_404(db, audit_id)
    return {"days": audit.retention_days, "expired_files": len(expired_files(db, audit))}


@router.put("")
def change(audit_id: int, payload: RetentionIn, db: Session = Depends(get_db),
           admin: models.User = Depends(admin_only)):
    audit = get_audit_or_404(db, audit_id)
    log_event(db, "retention.changed", actor=admin, entity_type="audit",
              entity_id=audit.id,
              details={"from": audit.retention_days, "to": payload.days})
    audit.retention_days = payload.days
    db.commit()
    return {"days": audit.retention_days}


@router.post("/purge")
def purge(audit_id: int, db: Session = Depends(get_db),
          admin: models.User = Depends(admin_only)):
    audit = get_audit_or_404(db, audit_id)
    files = expired_files(db, audit)
    names = [f.stored_filename for f in files]
    for f in files:
        f.purged_at = datetime.now(timezone.utc)
        log_event(db, "evidence.purged", actor=admin, entity_type="file",
                  entity_id=f.id, details={"sha256": f.sha256})
    db.commit()
    for name in names:  # delete only after the database change is saved
        (evidence_files.UPLOAD_DIR / name).unlink(missing_ok=True)
    return {"purged": len(names)}