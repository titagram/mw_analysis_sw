"""Compare API routes."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import require_any_role, require_researcher
from app.compare.schemas import (
    CompareComputeRequest,
    CompareCreateRequest,
    CompareResultResponse,
    CompareSessionResponse,
)
from app.compare.service import (
    compute_comparison,
    create_compare_session,
    get_analyses_for_compare,
    get_compare_session,
)
from app.db.models import User
from app.db.session import get_db

router = APIRouter(prefix="/compare", tags=["Compare"])


@router.post("", response_model=CompareSessionResponse, status_code=status.HTTP_201_CREATED)
async def create_saved_comparison(
    request: CompareCreateRequest,
    current_user: Annotated[User, Depends(require_researcher)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Create a saved comparison session."""
    if len(request.analysis_run_ids) < 2:
        raise HTTPException(
            status_code=400,
            detail="At least 2 analyses required for comparison",
        )
    
    # Verify all analyses exist and are done
    analyses = await get_analyses_for_compare(db, request.analysis_run_ids)
    if len(analyses) != len(request.analysis_run_ids):
        raise HTTPException(
            status_code=400,
            detail="Some analyses not found or not complete",
        )
    
    session = await create_compare_session(
        db,
        request.name,
        request.analysis_run_ids,
        current_user.id,
    )
    await db.commit()
    
    return CompareSessionResponse.model_validate(session)


@router.get("/{session_id}", response_model=CompareResultResponse)
async def get_comparison(
    session_id: str,
    _: Annotated[User, Depends(require_any_role)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Get a saved comparison session with computed results."""
    try:
        uid = uuid.UUID(session_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid session ID")
    
    session = await get_compare_session(db, uid)
    if not session:
        raise HTTPException(status_code=404, detail="Compare session not found")
    
    analyses = await get_analyses_for_compare(db, session.analysis_run_ids)
    result = compute_comparison(analyses)
    
    return CompareResultResponse(**result)


@router.post("/compute", response_model=CompareResultResponse)
async def compute_comparison_endpoint(
    request: CompareComputeRequest,
    _: Annotated[User, Depends(require_any_role)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Compute comparison without saving."""
    if len(request.analysis_run_ids) < 2:
        raise HTTPException(
            status_code=400,
            detail="At least 2 analyses required for comparison",
        )
    
    analyses = await get_analyses_for_compare(db, request.analysis_run_ids)
    if len(analyses) < 2:
        raise HTTPException(
            status_code=400,
            detail="At least 2 completed analyses required",
        )
    
    result = compute_comparison(analyses)
    return CompareResultResponse(**result)
