"""FastAPI main application."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.analyses.routes import router as analyses_router
from app.audit.routes import router as audit_router
from app.auth.routes import admin_router as users_admin_router
from app.auth.routes import router as auth_router
from app.compare.routes import router as compare_router
from app.config import get_settings
from app.db.session import engine
from app.samples.routes import router as samples_router

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler for startup/shutdown."""
    # Startup
    from app.auth.service import seed_admin_user
    from app.db.session import AsyncSessionLocal

    async with AsyncSessionLocal() as db:
        admin = await seed_admin_user(db, settings.admin_email, settings.admin_password)
        if admin:
            print(f"✓ Admin user seeded: {settings.admin_email}")
        else:
            print(f"→ Admin user already exists: {settings.admin_email}")
        await db.commit()

    yield

    # Shutdown
    await engine.dispose()


app = FastAPI(
    title="MW-Metrics API",
    description="Binary analysis metrics lab",
    version=settings.engine_version,
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth_router, prefix="/api")
app.include_router(users_admin_router, prefix="/api")
app.include_router(audit_router, prefix="/api")
app.include_router(samples_router, prefix="/api")
app.include_router(analyses_router, prefix="/api")
app.include_router(compare_router, prefix="/api")


@app.get("/api/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "version": settings.engine_version}
