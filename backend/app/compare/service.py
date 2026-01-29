"""Compare service for analysis comparison."""

import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.db.models import AnalysisRun, AnalysisStatus, CompareSession


async def get_analyses_for_compare(
    db: AsyncSession, analysis_ids: list[uuid.UUID]
) -> list[AnalysisRun]:
    """Get multiple analyses by IDs for comparison."""
    result = await db.execute(
        select(AnalysisRun)
        .options(joinedload(AnalysisRun.sample))
        .where(
            AnalysisRun.id.in_(analysis_ids),
            AnalysisRun.status == AnalysisStatus.DONE,
        )
    )
    return list(result.scalars().unique().all())


async def create_compare_session(
    db: AsyncSession,
    name: str,
    analysis_run_ids: list[uuid.UUID],
    created_by: uuid.UUID,
) -> CompareSession:
    """Create a new compare session."""
    session = CompareSession(
        name=name,
        analysis_run_ids=analysis_run_ids,
        created_by=created_by,
    )
    db.add(session)
    await db.flush()
    await db.refresh(session)
    return session


async def get_compare_session(
    db: AsyncSession, session_id: uuid.UUID
) -> CompareSession | None:
    """Get a compare session by ID."""
    result = await db.execute(
        select(CompareSession).where(CompareSession.id == session_id)
    )
    return result.scalar_one_or_none()


def compute_comparison(analyses: list[AnalysisRun]) -> dict[str, Any]:
    """
    Compute comparison data for multiple analyses.
    
    Returns structured data for frontend rendering:
    - Key metrics table
    - Entropy series for overlay chart
    - Compatibility warnings
    """
    if not analyses:
        return {"error": "No analyses provided"}
    
    # Check parameter compatibility
    block_sizes = set()
    for a in analyses:
        if a.metrics and "entropy" in a.metrics:
            block_sizes.add(a.metrics["entropy"].get("block_size", 256))
    
    compatible = len(block_sizes) <= 1
    
    # Build comparison table
    table = []
    entropy_series = []
    
    for analysis in analyses:
        metrics = analysis.metrics or {}
        
        row = {
            "analysis_id": str(analysis.id),
            "sample_name": analysis.sample.original_name if analysis.sample else "Unknown",
            "sample_sha256": analysis.sample.sha256[:16] if analysis.sample else None,
            "entropy_avg": metrics.get("entropy", {}).get("avg"),
            "entropy_max": metrics.get("entropy", {}).get("max"),
            "pct_blocks_gt_avg_ref": metrics.get("entropy", {}).get("pct_blocks_gt_avg_ref"),
            "pct_blocks_gt_max_ref": metrics.get("entropy", {}).get("pct_blocks_gt_max_ref"),
            "compressibility_ratio": metrics.get("compressibility", {}).get("ratio"),
            "chi_square": metrics.get("byte_stats", {}).get("chi_square_uniform"),
            "ioc": metrics.get("byte_stats", {}).get("ioc"),
            "is_pe": metrics.get("pe", {}).get("is_pe"),
            "size_bytes": metrics.get("file", {}).get("size_bytes"),
        }
        table.append(row)
        
        # Extract entropy series for overlay
        if metrics.get("entropy", {}).get("series"):
            series_data = {
                "analysis_id": str(analysis.id),
                "sample_name": analysis.sample.original_name if analysis.sample else "Unknown",
                "series": [
                    {"offset": point["offset"], "h": point["h"], "valid": point["valid"]}
                    for point in metrics["entropy"]["series"]
                ],
            }
            entropy_series.append(series_data)
    
    return {
        "compatible": compatible,
        "block_sizes": list(block_sizes),
        "warning": None if compatible else "Different block sizes detected. Entropy overlay may not be accurate.",
        "table": table,
        "entropy_series": entropy_series if compatible else [],
    }
