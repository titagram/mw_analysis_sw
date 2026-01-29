"""Analysis service layer."""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.config import get_settings
from app.db.models import AnalysisRun, AnalysisStatus, Sample

settings = get_settings()


async def get_analysis_by_id(
    db: AsyncSession, analysis_id: uuid.UUID
) -> AnalysisRun | None:
    """Get an analysis run by ID with sample info."""
    result = await db.execute(
        select(AnalysisRun)
        .options(joinedload(AnalysisRun.sample))
        .where(AnalysisRun.id == analysis_id)
    )
    return result.scalar_one_or_none()


async def get_analyses(
    db: AsyncSession,
    status: AnalysisStatus | None = None,
    sample_id: uuid.UUID | None = None,
    created_from: datetime | None = None,
    created_to: datetime | None = None,
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[AnalysisRun], int]:
    """Get analyses with optional filters."""
    query = select(AnalysisRun).options(joinedload(AnalysisRun.sample))
    count_query = select(func.count(AnalysisRun.id))
    
    if status:
        query = query.where(AnalysisRun.status == status)
        count_query = count_query.where(AnalysisRun.status == status)
    
    if sample_id:
        query = query.where(AnalysisRun.sample_id == sample_id)
        count_query = count_query.where(AnalysisRun.sample_id == sample_id)
    
    if created_from:
        query = query.where(AnalysisRun.created_at >= created_from)
        count_query = count_query.where(AnalysisRun.created_at >= created_from)
    
    if created_to:
        query = query.where(AnalysisRun.created_at <= created_to)
        count_query = count_query.where(AnalysisRun.created_at <= created_to)
    
    # Get total count
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0
    
    # Get paginated results
    query = query.order_by(AnalysisRun.created_at.desc()).limit(limit).offset(offset)
    result = await db.execute(query)
    analyses = list(result.scalars().unique().all())
    
    return analyses, total


async def cancel_analysis(db: AsyncSession, analysis: AnalysisRun) -> bool:
    """Cancel an analysis if it's still queued or running."""
    if analysis.status not in (AnalysisStatus.QUEUED, AnalysisStatus.RUNNING):
        return False
    
    analysis.status = AnalysisStatus.CANCELED
    analysis.finished_at = datetime.now()
    await db.flush()
    return True


async def get_overview_stats(db: AsyncSession) -> dict[str, Any]:
    """Get overview statistics for the dashboard."""
    # Total samples
    samples_result = await db.execute(
        select(func.count(Sample.id)).where(Sample.deleted_at.is_(None))
    )
    total_samples = samples_result.scalar() or 0
    
    # Total analyses
    analyses_result = await db.execute(select(func.count(AnalysisRun.id)))
    total_analyses = analyses_result.scalar() or 0
    
    # Analyses by status
    status_counts = {}
    for status in AnalysisStatus:
        result = await db.execute(
            select(func.count(AnalysisRun.id)).where(AnalysisRun.status == status)
        )
        status_counts[status.value] = result.scalar() or 0
    
    # PE vs non-PE samples
    pe_result = await db.execute(
        select(func.count(Sample.id)).where(
            Sample.deleted_at.is_(None), Sample.is_pe == True
        )
    )
    pe_samples = pe_result.scalar() or 0
    
    return {
        "total_samples": total_samples,
        "total_analyses": total_analyses,
        "analyses_by_status": status_counts,
        "pe_samples": pe_samples,
        "non_pe_samples": total_samples - pe_samples,
    }


async def get_recent_analyses(
    db: AsyncSession, limit: int = 20
) -> list[AnalysisRun]:
    """Get the most recent analyses."""
    result = await db.execute(
        select(AnalysisRun)
        .options(joinedload(AnalysisRun.sample))
        .order_by(AnalysisRun.created_at.desc())
        .limit(limit)
    )
    return list(result.scalars().unique().all())
