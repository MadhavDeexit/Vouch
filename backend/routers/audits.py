from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from activity import log_event

import models
import schemas
from database import get_db
from security import get_current_user, require_role

# Every endpoint in this router needs a valid login.
router = APIRouter(
    prefix="/audits", tags=["audits"], dependencies=[Depends(get_current_user)]
)


def get_audit_or_404(db: Session, audit_id: int) -> models.Audit:
    audit = db.get(models.Audit, audit_id)
    if audit is None:
        raise HTTPException(status_code=404, detail="Audit not found")
    return audit


@router.post("", response_model=schemas.AuditOut, status_code=201)
def create_audit(
    payload: schemas.AuditCreate,
    db: Session = Depends(get_db),
    admin: models.User = Depends(require_role("admin")),
):
    audit = models.Audit(**payload.model_dump())
    db.add(audit)
    db.flush()
    log_event(db, "audit.created", actor=admin, entity_type="audit", entity_id=audit.id)
    db.commit()
    db.refresh(audit)
    return audit


@router.get("", response_model=list[schemas.AuditOut])
def list_audits(db: Session = Depends(get_db)):
    return db.scalars(select(models.Audit).order_by(models.Audit.id)).all()


@router.get("/{audit_id}", response_model=schemas.AuditOut)
def read_audit(audit_id: int, db: Session = Depends(get_db)):
    return get_audit_or_404(db, audit_id)


@router.post(
    "/{audit_id}/controls", response_model=schemas.ControlOut, status_code=201
)
def add_control(
    audit_id: int,
    payload: schemas.ControlCreate,
    db: Session = Depends(get_db),
    admin: models.User = Depends(require_role("admin")),
):
    get_audit_or_404(db, audit_id)
    control = models.Control(audit_id=audit_id, **payload.model_dump())
    db.add(control)
    db.flush()
    log_event(db, "control.created", actor=admin, entity_type="control", entity_id=control.id)
    db.commit()
    db.refresh(control)
    return control


@router.get("/{audit_id}/controls", response_model=list[schemas.ControlOut])
def list_controls(audit_id: int, db: Session = Depends(get_db)):
    get_audit_or_404(db, audit_id)
    return db.scalars(
        select(models.Control)
        .where(models.Control.audit_id == audit_id)
        .order_by(models.Control.id)
    ).all()