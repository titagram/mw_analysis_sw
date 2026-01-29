"""Authentication API routes."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_active_user, require_admin
from app.auth.schemas import (
    LoginRequest,
    TokenResponse,
    UserCreate,
    UserResponse,
    UserUpdate,
)
from app.auth.security import create_access_token
from app.auth.service import (
    authenticate_user,
    create_user,
    get_all_users,
    get_user_by_email,
    get_user_by_id,
    update_user,
)
from app.audit.service import log_action
from app.db.models import User
from app.db.session import get_db

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/login", response_model=TokenResponse)
async def login(
    request: LoginRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Authenticate user and return JWT token."""
    user = await authenticate_user(db, request.email, request.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token = create_access_token(data={"sub": str(user.id)})
    await log_action(db, user.id, "LOGIN", meta={"email": user.email})

    return TokenResponse(
        access_token=access_token,
        user=UserResponse.model_validate(user),
    )


@router.get("/me", response_model=UserResponse)
async def get_me(
    current_user: Annotated[User, Depends(get_current_active_user)],
):
    """Get current user info."""
    return UserResponse.model_validate(current_user)


# Admin routes for user management
admin_router = APIRouter(prefix="/admin/users", tags=["Admin - Users"])


@admin_router.get("", response_model=list[UserResponse])
async def list_users(
    _: Annotated[User, Depends(require_admin)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """List all users (admin only)."""
    users = await get_all_users(db)
    return [UserResponse.model_validate(u) for u in users]


@admin_router.post("", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def create_new_user(
    request: UserCreate,
    admin: Annotated[User, Depends(require_admin)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Create a new user (admin only)."""
    existing = await get_user_by_email(db, request.email)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered",
        )
    user = await create_user(db, request)
    await log_action(
        db,
        admin.id,
        "CREATE_USER",
        entity_type="user",
        entity_id=user.id,
        meta={"email": user.email, "role": user.role.value},
    )
    return UserResponse.model_validate(user)


@admin_router.patch("/{user_id}", response_model=UserResponse)
async def update_existing_user(
    user_id: str,
    request: UserUpdate,
    admin: Annotated[User, Depends(require_admin)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Update a user (admin only)."""
    import uuid as uuid_lib

    try:
        uid = uuid_lib.UUID(user_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid user ID")

    user = await get_user_by_id(db, uid)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if request.email:
        existing = await get_user_by_email(db, request.email)
        if existing and existing.id != user.id:
            raise HTTPException(status_code=400, detail="Email already in use")

    updated = await update_user(
        db,
        user,
        email=request.email,
        password=request.password,
        role=request.role,
        is_active=request.is_active,
    )
    await log_action(
        db,
        admin.id,
        "UPDATE_USER",
        entity_type="user",
        entity_id=user.id,
    )
    return UserResponse.model_validate(updated)
