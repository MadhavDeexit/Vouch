from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from activity import log_event
import models
import schemas
from database import get_db
from security import get_current_user, get_visible_request_or_404

router = APIRouter(tags=["reviews"])


@router.post(
    "/requests/{request_id}/review",
    response_model=schemas.ReviewOut,
    status_code=201,
)
def review_request(
    request_id: int,
    payload: schemas.ReviewCreate,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    req = get_visible_request_or_404(db, request_id, user)
    if req.reviewer_id != user.id:
        raise HTTPException(
            status_code=403,
            detail="Only the assigned reviewer can review this request",
        )
    if req.status != "submitted":
        raise HTTPException(
            status_code=409,
            detail=f"Only submitted requests can be reviewed (current: {req.status})",
        )
    review = models.Review(
        request_id=request_id,
        reviewer_id=user.id,
        decision=payload.decision,
        comment=payload.comment,
    )
    req.status = payload.decision
    db.add(review)
    log_event(db, f"request.{payload.decision}", actor=user, entity_type="request",
              entity_id=request_id, details={"comment": payload.comment})
    db.commit()
    db.refresh(review)
    return review


@router.get("/requests/{request_id}/reviews", response_model=list[schemas.ReviewOut])
def list_reviews(
    request_id: int,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    get_visible_request_or_404(db, request_id, user)
    return db.scalars(
        select(models.Review)
        .where(models.Review.request_id == request_id)
        .order_by(models.Review.id)
    ).all()