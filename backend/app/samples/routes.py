"""Sample upload and management API routes."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.audit.service import log_action
from app.auth.dependencies import require_admin, require_any_role, require_researcher
from app.db.models import User
from app.db.session import get_db
from app.samples.schemas import (
    SampleLabelsUpdate,
    SampleListResponse,
    SampleResponse,
    SampleUploadResponse,
)
from app.samples.service import (
    create_analysis_run,
    create_sample,
    get_sample_by_id,
    get_samples,
    soft_delete_sample,
)
from app.config import get_settings

settings = get_settings()

router = APIRouter(prefix="/samples", tags=["Samples"])


@router.post("/upload", response_model=SampleUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_sample(
    file: Annotated[UploadFile, File(...)],
    current_user: Annotated[User, Depends(require_researcher)],
    db: Annotated[AsyncSession, Depends(get_db)],
    analyze: bool = Query(True, description="Start analysis after upload"),
):
    """
    Upload a binary sample for analysis.
    
    - Deduplicates based on SHA-256 hash
    - Optionally starts an analysis run
    """
    # Read file content
    file_bytes = await file.read()
    
    # Check file size
    max_size = settings.max_upload_size_mb * 1024 * 1024
    if len(file_bytes) > max_size:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File too large. Maximum size is {settings.max_upload_size_mb}MB",
        )
    
    if len(file_bytes) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Empty file not allowed",
        )
    
    # Create sample (with deduplication)
    sample, is_new = await create_sample(
        db,
        file_bytes,
        file.filename or "unknown",
        uploaded_by=current_user.id,
    )
    
    # Log the upload
    await log_action(
        db,
        current_user.id,
        "UPLOAD",
        entity_type="sample",
        entity_id=sample.id,
        meta={"sha256": sample.sha256, "original_name": sample.original_name, "is_new": is_new},
    )
    
    # Start analysis if requested
    analysis_run_id = None
    if analyze:
        analysis = await create_analysis_run(db, sample.id, current_user.id)
        analysis_run_id = analysis.id
        await log_action(
            db,
            current_user.id,
            "ANALYSIS_START",
            entity_type="analysis_run",
            entity_id=analysis.id,
            meta={"sample_id": str(sample.id)},
        )
    
    await db.commit()
    
    return SampleUploadResponse(
        sample=SampleResponse.model_validate(sample),
        is_new=is_new,
        analysis_run_id=analysis_run_id,
    )


@router.get("", response_model=SampleListResponse)
async def list_samples(
    _: Annotated[User, Depends(require_any_role)],
    db: Annotated[AsyncSession, Depends(get_db)],
    q: str | None = Query(None, description="Search by filename"),
    is_pe: bool | None = Query(None),
    dataset: str | None = Query(None),
    tag: str | None = Query(None),
    limit: int = Query(50, le=200),
    offset: int = Query(0),
):
    """List samples with optional filters."""
    samples, total = await get_samples(
        db,
        q=q,
        is_pe=is_pe,
        dataset=dataset,
        tag=tag,
        limit=limit,
        offset=offset,
    )
    return SampleListResponse(
        items=[SampleResponse.model_validate(s) for s in samples],
        total=total,
    )


@router.get("/{sample_id}", response_model=SampleResponse)
async def get_sample(
    sample_id: str,
    _: Annotated[User, Depends(require_any_role)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Get a single sample by ID."""
    try:
        uid = uuid.UUID(sample_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid sample ID")
    
    sample = await get_sample_by_id(db, uid)
    if not sample:
        raise HTTPException(status_code=404, detail="Sample not found")
    
    return SampleResponse.model_validate(sample)


@router.patch("/{sample_id}/labels", response_model=SampleResponse)
async def update_sample_labels(
    sample_id: str,
    request: SampleLabelsUpdate,
    current_user: Annotated[User, Depends(require_researcher)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Update labels for a sample."""
    try:
        uid = uuid.UUID(sample_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid sample ID")
    
    sample = await get_sample_by_id(db, uid)
    if not sample:
        raise HTTPException(status_code=404, detail="Sample not found")
    
    sample.labels = request.labels
    await db.commit()
    await db.refresh(sample)
    
    return SampleResponse.model_validate(sample)


@router.delete("/{sample_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_sample(
    sample_id: str,
    admin: Annotated[User, Depends(require_admin)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Soft delete a sample (admin only)."""
    try:
        uid = uuid.UUID(sample_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid sample ID")
    
    sample = await get_sample_by_id(db, uid)
    if not sample:
        raise HTTPException(status_code=404, detail="Sample not found")
    
    await soft_delete_sample(db, sample)
    await log_action(
        db,
        admin.id,
        "DELETE_SAMPLE",
        entity_type="sample",
        entity_id=sample.id,
        meta={"sha256": sample.sha256},
    )
    await db.commit()
