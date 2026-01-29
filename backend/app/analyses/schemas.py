"""Pydantic schemas for analyses."""

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel

from app.db.models import AnalysisStatus


class AnalysisParameters(BaseModel):
    """Analysis parameters with defaults."""
    block_size: int = 256
    nonzero_ratio_min: float = 0.5
    sliding_window: bool = False
    sliding_step: int = 64
    compressor: str = "zlib"


class AnalysisCreateRequest(BaseModel):
    """Request to create a new analysis."""
    sample_id: uuid.UUID
    parameters: AnalysisParameters = AnalysisParameters()


class AnalysisRunResponse(BaseModel):
    """Analysis run response."""
    id: uuid.UUID
    sample_id: uuid.UUID
    status: AnalysisStatus
    engine_version: str
    parameters: dict[str, Any]
    started_at: datetime | None
    finished_at: datetime | None
    error_message: str | None
    created_at: datetime
    
    # Include sample info for convenience
    sample_sha256: str | None = None
    sample_name: str | None = None
    
    model_config = {"from_attributes": True}


class AnalysisRunWithMetrics(AnalysisRunResponse):
    """Analysis run with full metrics included."""
    metrics: dict[str, Any] | None
    metrics_hash: str | None


class AnalysisListResponse(BaseModel):
    """Paginated list of analyses."""
    items: list[AnalysisRunResponse]
    total: int
