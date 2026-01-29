"""Pydantic schemas for compare."""

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel


class CompareCreateRequest(BaseModel):
    """Request to create a compare session."""
    name: str
    analysis_run_ids: list[uuid.UUID]


class CompareComputeRequest(BaseModel):
    """Request to compute comparison without saving."""
    analysis_run_ids: list[uuid.UUID]


class CompareSessionResponse(BaseModel):
    """Compare session response."""
    id: uuid.UUID
    name: str
    analysis_run_ids: list[uuid.UUID]
    created_at: datetime
    
    model_config = {"from_attributes": True}


class CompareResultResponse(BaseModel):
    """Comparison result response."""
    compatible: bool
    block_sizes: list[int]
    warning: str | None
    table: list[dict[str, Any]]
    entropy_series: list[dict[str, Any]]
