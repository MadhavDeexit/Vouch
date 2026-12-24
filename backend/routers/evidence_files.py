import hashlib
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from security import get_current_user, get_visible_request_or_404
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session
from activity import log_event

import models
import schemas
from config import ALLOWED_EXTENSIONS, MAX_UPLOAD_BYTES, UPLOAD_DIR
from database import get_db

router = APIRouter(tags=["evidence files"])

# The first bytes of a genuine file of these types.
SIGNATURES = {
    ".pdf": b"%PDF",
    ".png": b"\x89PNG",
    ".jpg": b"\xff\xd8\xff",
    ".jpeg": b"\xff\xd8\xff",
}


@router.post(
    "/requests/{request_id}/files",
    response_model=schemas.FileOut,
    status_code=201,
)
def upload_file(
    request_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    req = get_visible_request_or_404(db, request_id, user)
    if user.id != req.owner_id:
        raise HTTPException(
            status_code=403, detail="Only the request owner can upload evidence"
        )
    if req.status not in ("pending", "rejected"):
        raise HTTPException(
            status_code=409, detail=f"Cannot upload while status is '{req.status}'"
        )

    # Keep only the final part of the name, so "../../x.txt" becomes "x.txt".
    original = Path(file.filename or "").name
    ext = Path(original).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail="File type not allowed")

    UPLOAD_DIR.mkdir(exist_ok=True)
    stored_name = f"{uuid.uuid4().hex}{ext}"  # random name, never the user's
    dest = UPLOAD_DIR / stored_name

    sha = hashlib.sha256()
    size = 0
    first_chunk = True
    try:
        with open(dest, "wb") as out:
            while chunk := file.file.read(1024 * 1024):
                if first_chunk:
                    signature = SIGNATURES.get(ext)
                    if signature and not chunk.startswith(signature):
                        raise HTTPException(
                            status_code=400,
                            detail="File content does not match its extension",
                        )
                    first_chunk = False
                size += len(chunk)
                if size > MAX_UPLOAD_BYTES:
                    raise HTTPException(
                        status_code=413, detail="File too large (max 10 MB)"
                    )
                sha.update(chunk)
                out.write(chunk)
    except HTTPException:
        dest.unlink(missing_ok=True)  # throw away the partial file
        raise

    if size == 0:
        dest.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail="Empty file")

    record = models.EvidenceFile(
        request_id=request_id,
        original_filename=original,
        stored_filename=stored_name,
        content_type=file.content_type,
        size_bytes=size,
        sha256=sha.hexdigest(),
        uploaded_by_id=user.id
    )
    req.status = "submitted"
    db.add(record)
    db.flush()
    log_event(db, "evidence.uploaded", actor=user, entity_type="request",
              entity_id=request_id,
              details={"file_id": record.id, "sha256": record.sha256})
    db.commit()
    db.refresh(record)
    return record


@router.get("/requests/{request_id}/files", response_model=list[schemas.FileOut])
def list_files(
    request_id: int,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    get_visible_request_or_404(db, request_id, user)
    return db.scalars(
        select(models.EvidenceFile)
        .where(models.EvidenceFile.request_id == request_id)
        .order_by(models.EvidenceFile.id)
    ).all()


@router.get("/files/{file_id}/download")
def download_file(
    file_id: int,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    record = db.get(models.EvidenceFile, file_id)
    if record is None:
        raise HTTPException(status_code=404, detail="File not found")
    # Same visibility rule as the request the file belongs to.
    get_visible_request_or_404(db, record.request_id, user)
    path = UPLOAD_DIR / record.stored_filename
    if not path.is_file():
        raise HTTPException(status_code=404, detail="File missing on disk")
    log_event(db, "evidence.downloaded", actor=user, entity_type="file", entity_id=record.id)
    db.commit()
    return FileResponse(
        path,
        filename=record.original_filename,
        media_type="application/octet-stream",
    )