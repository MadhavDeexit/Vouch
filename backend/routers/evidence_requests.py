from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session
from activity import log_event

import models
import schemas
from database import get_db
from routers.audits import get_audit_or_404
from security import get_current_user, get_visible_request_or_404, require_role

router = APIRouter(
    tags=["evidence requests"], dependencies=[Depends(get_current_user)]
)


@router.post(
    "/controls/{control_id}/requests",
    response_model=schemas.RequestOut,
    status_code=201,
)
def create_request(
    control_id: int,
    payload: schemas.RequestCreate,
    db: Session = Depends(get_db),
    admin: models.User = Depends(require_role("admin")),
):
    if db.get(models.Control, control_id) is None:
        raise HTTPException(status_code=404, detail="Control not found")
    if db.get(models.User, payload.owner_id) is None:
        raise HTTPException(status_code=400, detail="Owner not found")
    if payload.reviewer_id is not None:
        reviewer = db.get(models.User, payload.reviewer_id)
        if reviewer is None or reviewer.role != "reviewer":
            raise HTTPException(
                status_code=400,
                detail="Reviewer must be an existing user with the reviewer role",
            )
    req = models.EvidenceRequest(control_id=control_id, **payload.model_dump())
    db.add(req)
    db.flush()
    log_event(db, "request.created", actor=admin, entity_type="request", entity_id=req.id)
    db.commit()
    db.refresh(req)
    return req


@router.get("/requests", response_model=list[schemas.RequestOut])
def list_requests(
    status: schemas.Status | None = None,
    overdue: bool = False,
    owner_id: int | None = None,
    audit_id: int | None = None,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    stmt = select(models.EvidenceRequest)
    if user.role != "admin":
        # Non-admins only ever see requests they own or review.
        stmt = stmt.where(
            or_(
                models.EvidenceRequest.owner_id == user.id,
                models.EvidenceRequest.reviewer_id == user.id,
            )
        )
    if audit_id is not None:
        stmt = stmt.join(
            models.Control, models.EvidenceRequest.control_id == models.Control.id
        ).where(models.Control.audit_id == audit_id)
    if status is not None:
        stmt = stmt.where(models.EvidenceRequest.status == status)
    if owner_id is not None:
        stmt = stmt.where(models.EvidenceRequest.owner_id == owner_id)
    if overdue:
        stmt = stmt.where(
            models.EvidenceRequest.due_date < date.today(),
            models.EvidenceRequest.status != "approved",
        )
    return db.scalars(stmt.order_by(models.EvidenceRequest.due_date)).all()


@router.get("/requests/{request_id}", response_model=schemas.RequestOut)
def read_request(
    request_id: int,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    return get_visible_request_or_404(db, request_id, user)


@router.get("/audits/{audit_id}/summary", response_model=schemas.AuditSummary)
def audit_summary(
    audit_id: int,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    get_audit_or_404(db, audit_id)
    base = (
        select(models.EvidenceRequest)
        .join(models.Control, models.EvidenceRequest.control_id == models.Control.id)
        .where(models.Control.audit_id == audit_id)
    )
    if user.role != "admin":
        base = base.where(
            or_(
                models.EvidenceRequest.owner_id == user.id,
                models.EvidenceRequest.reviewer_id == user.id,
            )
        )
    in_audit = base.subquery()
    rows = db.execute(
        select(in_audit.c.status, func.count()).group_by(in_audit.c.status)
    ).all()
    counts = {status: n for status, n in rows}
    overdue = db.scalar(
        select(func.count())
        .select_from(in_audit)
        .where(in_audit.c.due_date < date.today(), in_audit.c.status != "approved")
    )
    return {
        "total": sum(counts.values()),
        "pending": counts.get("pending", 0),
        "submitted": counts.get("submitted", 0),
        "approved": counts.get("approved", 0),
        "rejected": counts.get("rejected", 0),
        "overdue": overdue or 0,
    }