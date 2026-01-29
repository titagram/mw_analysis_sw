"""Sample storage and management service."""

import hashlib
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import magic
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.db.models import AnalysisRun, AnalysisStatus, Sample

settings = get_settings()


def get_storage_path(sha256: str) -> str:
    """Generate storage path from SHA-256 hash (2-level directory structure)."""
    return os.path.join(
        settings.samples_storage_path,
        sha256[:2],
        sha256[2:4],
        sha256,
    )


async def compute_sha256(file_bytes: bytes) -> str:
    """Compute SHA-256 hash of file bytes."""
    return hashlib.sha256(file_bytes).hexdigest()


def detect_mime_type(file_bytes: bytes) -> str:
    """Detect MIME type from file content using magic bytes."""
    return magic.from_buffer(file_bytes, mime=True)


async def save_file_to_storage(file_bytes: bytes, sha256: str) -> str:
    """Save file bytes to storage and return the path."""
    storage_path = get_storage_path(sha256)
    os.makedirs(os.path.dirname(storage_path), exist_ok=True)
    
    with open(storage_path, "wb") as f:
        f.write(file_bytes)
    
    return storage_path


async def get_sample_by_sha256(db: AsyncSession, sha256: str) -> Sample | None:
    """Get a sample by its SHA-256 hash."""
    result = await db.execute(
        select(Sample).where(Sample.sha256 == sha256, Sample.deleted_at.is_(None))
    )
    return result.scalar_one_or_none()


async def get_sample_by_id(db: AsyncSession, sample_id: uuid.UUID) -> Sample | None:
    """Get a sample by its ID."""
    result = await db.execute(
        select(Sample).where(Sample.id == sample_id, Sample.deleted_at.is_(None))
    )
    return result.scalar_one_or_none()


async def create_sample(
    db: AsyncSession,
    file_bytes: bytes,
    original_name: str,
    uploaded_by: uuid.UUID | None = None,
) -> tuple[Sample, bool]:
    """
    Create a new sample or return existing one if duplicate.
    Returns (sample, is_new).
    """
    sha256 = await compute_sha256(file_bytes)
    
    # Check for existing sample (deduplication)
    existing = await get_sample_by_sha256(db, sha256)
    if existing:
        return existing, False
    
    # Detect MIME type
    mime_type = detect_mime_type(file_bytes)
    
    # Check if it's a PE file
    is_pe = file_bytes[:2] == b'MZ' if len(file_bytes) >= 2 else False
    
    # Save to storage
    storage_path = await save_file_to_storage(file_bytes, sha256)
    
    # Create sample record
    sample = Sample(
        sha256=sha256,
        original_name=original_name,
        mime_type=mime_type,
        size_bytes=len(file_bytes),
        storage_path=storage_path,
        uploaded_by=uploaded_by,
        is_pe=is_pe,
    )
    db.add(sample)
    await db.flush()
    await db.refresh(sample)
    
    return sample, True


async def create_analysis_run(
    db: AsyncSession,
    sample_id: uuid.UUID,
    requested_by: uuid.UUID | None = None,
    parameters: dict[str, Any] | None = None,
) -> AnalysisRun:
    """Create a new analysis run in queued status."""
    default_params = {
        "block_size": 256,
        "nonzero_ratio_min": 0.5,
        "sliding_window": False,
        "sliding_step": 64,
        "compressor": "zlib",
    }
    if parameters:
        default_params.update(parameters)
    
    analysis = AnalysisRun(
        sample_id=sample_id,
        requested_by=requested_by,
        status=AnalysisStatus.QUEUED,
        engine_version=settings.engine_version,
        parameters=default_params,
    )
    db.add(analysis)
    await db.flush()
    await db.refresh(analysis)
    return analysis


async def get_samples(
    db: AsyncSession,
    q: str | None = None,
    is_pe: bool | None = None,
    dataset: str | None = None,
    tag: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[Sample], int]:
    """Get samples with optional filters."""
    query = select(Sample).where(Sample.deleted_at.is_(None))
    count_query = select(func.count(Sample.id)).where(Sample.deleted_at.is_(None))
    
    if q:
        query = query.where(Sample.original_name.ilike(f"%{q}%"))
        count_query = count_query.where(Sample.original_name.ilike(f"%{q}%"))
    
    if is_pe is not None:
        query = query.where(Sample.is_pe == is_pe)
        count_query = count_query.where(Sample.is_pe == is_pe)
    
    if dataset:
        query = query.where(Sample.labels["dataset"].astext == dataset)
        count_query = count_query.where(Sample.labels["dataset"].astext == dataset)
    
    if tag:
        query = query.where(Sample.labels["tag"].contains([tag]))
        count_query = count_query.where(Sample.labels["tag"].contains([tag]))
    
    # Get total count
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0
    
    # Get paginated results
    query = query.order_by(Sample.uploaded_at.desc()).limit(limit).offset(offset)
    result = await db.execute(query)
    samples = list(result.scalars().all())
    
    return samples, total


async def soft_delete_sample(db: AsyncSession, sample: Sample) -> None:
    """Soft delete a sample."""
    sample.deleted_at = datetime.now(timezone.utc)
    await db.flush()


async def load_sample_bytes(sample: Sample) -> bytes:
    """Load sample bytes from storage."""
    with open(sample.storage_path, "rb") as f:
        return f.read()
