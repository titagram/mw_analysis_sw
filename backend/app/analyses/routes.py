"""Analysis API routes."""

import uuid
from datetime import datetime
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.analyses.schemas import (
    AnalysisCreateRequest,
    AnalysisListResponse,
    AnalysisRunResponse,
    AnalysisRunWithMetrics,
)
from app.analyses.service import (
    cancel_analysis,
    get_analyses,
    get_analysis_by_id,
    get_overview_stats,
    get_recent_analyses,
)
from app.audit.service import log_action
from app.auth.dependencies import require_any_role, require_researcher
from app.db.models import AnalysisStatus, User
from app.db.session import get_db
from app.samples.service import create_analysis_run, get_sample_by_id

router = APIRouter(prefix="/analyses", tags=["Analyses"])


def analysis_to_response(analysis) -> AnalysisRunResponse:
    """Convert AnalysisRun to response schema."""
    return AnalysisRunResponse(
        id=analysis.id,
        sample_id=analysis.sample_id,
        status=analysis.status,
        engine_version=analysis.engine_version,
        parameters=analysis.parameters,
        started_at=analysis.started_at,
        finished_at=analysis.finished_at,
        error_message=analysis.error_message,
        created_at=analysis.created_at,
        sample_sha256=analysis.sample.sha256 if analysis.sample else None,
        sample_name=analysis.sample.original_name if analysis.sample else None,
    )


@router.post("", response_model=AnalysisRunResponse, status_code=status.HTTP_201_CREATED)
async def create_analysis(
    request: AnalysisCreateRequest,
    current_user: Annotated[User, Depends(require_researcher)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Create a new analysis run for an existing sample."""
    sample = await get_sample_by_id(db, request.sample_id)
    if not sample:
        raise HTTPException(status_code=404, detail="Sample not found")
    
    analysis = await create_analysis_run(
        db,
        sample.id,
        current_user.id,
        request.parameters.model_dump(),
    )
    
    await log_action(
        db,
        current_user.id,
        "ANALYSIS_START",
        entity_type="analysis_run",
        entity_id=analysis.id,
        meta={"sample_id": str(sample.id)},
    )
    await db.commit()
    
    # Reload with sample info
    analysis = await get_analysis_by_id(db, analysis.id)
    return analysis_to_response(analysis)


@router.get("", response_model=AnalysisListResponse)
async def list_analyses(
    _: Annotated[User, Depends(require_any_role)],
    db: Annotated[AsyncSession, Depends(get_db)],
    status_filter: AnalysisStatus | None = Query(None, alias="status"),
    sample_id: uuid.UUID | None = Query(None),
    created_from: datetime | None = Query(None),
    created_to: datetime | None = Query(None),
    limit: int = Query(50, le=200),
    offset: int = Query(0),
):
    """List analyses with optional filters."""
    analyses, total = await get_analyses(
        db,
        status=status_filter,
        sample_id=sample_id,
        created_from=created_from,
        created_to=created_to,
        limit=limit,
        offset=offset,
    )
    return AnalysisListResponse(
        items=[analysis_to_response(a) for a in analyses],
        total=total,
    )


@router.get("/overview")
async def get_dashboard_overview(
    _: Annotated[User, Depends(require_any_role)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict[str, Any]:
    """Get overview statistics for the dashboard."""
    stats = await get_overview_stats(db)
    recent = await get_recent_analyses(db, limit=20)
    
    return {
        **stats,
        "recent_analyses": [analysis_to_response(a) for a in recent],
    }


@router.get("/{analysis_id}", response_model=AnalysisRunWithMetrics)
async def get_analysis(
    analysis_id: str,
    _: Annotated[User, Depends(require_any_role)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Get a single analysis with metrics."""
    try:
        uid = uuid.UUID(analysis_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid analysis ID")
    
    analysis = await get_analysis_by_id(db, uid)
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found")
    
    return AnalysisRunWithMetrics(
        id=analysis.id,
        sample_id=analysis.sample_id,
        status=analysis.status,
        engine_version=analysis.engine_version,
        parameters=analysis.parameters,
        started_at=analysis.started_at,
        finished_at=analysis.finished_at,
        error_message=analysis.error_message,
        created_at=analysis.created_at,
        sample_sha256=analysis.sample.sha256 if analysis.sample else None,
        sample_name=analysis.sample.original_name if analysis.sample else None,
        metrics=analysis.metrics,
        metrics_hash=analysis.metrics_hash,
    )


@router.get("/{analysis_id}/metrics")
async def get_analysis_metrics(
    analysis_id: str,
    _: Annotated[User, Depends(require_any_role)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict[str, Any]:
    """Get only the metrics for an analysis."""
    try:
        uid = uuid.UUID(analysis_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid analysis ID")
    
    analysis = await get_analysis_by_id(db, uid)
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found")
    
    if analysis.status != AnalysisStatus.DONE:
        raise HTTPException(
            status_code=400,
            detail=f"Analysis not complete. Status: {analysis.status.value}",
        )
    
    return analysis.metrics or {}


@router.post("/{analysis_id}/cancel", status_code=status.HTTP_204_NO_CONTENT)
async def cancel_analysis_run(
    analysis_id: str,
    current_user: Annotated[User, Depends(require_researcher)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Cancel a queued or running analysis."""
    try:
        uid = uuid.UUID(analysis_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid analysis ID")
    
    analysis = await get_analysis_by_id(db, uid)
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found")
    
    success = await cancel_analysis(db, analysis)
    if not success:
        raise HTTPException(
            status_code=400,
            detail=f"Cannot cancel analysis in status: {analysis.status.value}",
        )
    
    await log_action(
        db,
        current_user.id,
        "ANALYSIS_CANCEL",
        entity_type="analysis_run",
        entity_id=analysis.id,
    )
    await db.commit()
