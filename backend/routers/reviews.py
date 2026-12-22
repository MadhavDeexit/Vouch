from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

import models
import schemas
from database import get_db

router = APIRouter(tags=["reviews"])


@router.post(
    "/requests/{request_id}/review",
    response_model=schemas.ReviewOut,
    status_code=201,
)
def review_request(
    request_id: int, payload: schemas.ReviewCreate, db: Session = Depends(get_db)
):
    req = db.get(models.EvidenceRequest, request_id)
    if req is None:
        raise HTTPException(status_code=404, detail="Request not found")
    if db.get(models.User, payload.user_id) is None:
        raise HTTPException(status_code=400, detail="User not found")
    if req.reviewer_id != payload.user_id:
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
        reviewer_id=payload.user_id,
        decision=payload.decision,
        comment=payload.comment,
    )
    req.status = payload.decision
    db.add(review)
    db.commit()
    db.refresh(review)
    return review


@router.get("/requests/{request_id}/reviews", response_model=list[schemas.ReviewOut])
def list_reviews(request_id: int, db: Session = Depends(get_db)):
    if db.get(models.EvidenceRequest, request_id) is None:
        raise HTTPException(status_code=404, detail="Request not found")
    return db.scalars(
        select(models.Review)
        .where(models.Review.request_id == request_id)
        .order_by(models.Review.id)
    ).all()