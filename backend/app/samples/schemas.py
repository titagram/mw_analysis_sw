"""Pydantic schemas for samples."""

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel


class SampleResponse(BaseModel):
    """Sample data response."""

    id: uuid.UUID
    sha256: str
    original_name: str | None
    mime_type: str | None
    size_bytes: int
    is_pe: bool | None
    pe_machine: str | None
    labels: dict[str, Any]
    uploaded_at: datetime

    model_config = {"from_attributes": True}


class SampleUploadResponse(BaseModel):
    """Response after uploading a sample."""

    sample: SampleResponse
    is_new: bool
    analysis_run_id: uuid.UUID | None = None


class SampleListResponse(BaseModel):
    """Paginated list of samples."""

    items: list[SampleResponse]
    total: int


class SampleLabelsUpdate(BaseModel):
    """Update labels for a sample."""

    labels: dict[str, Any]
