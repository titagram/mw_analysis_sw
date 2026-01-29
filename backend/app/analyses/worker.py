"""Analysis worker module.

Polls the database for queued analysis jobs and processes them.
Uses SELECT FOR UPDATE SKIP LOCKED for safe concurrent execution.
"""

import asyncio
import traceback
from datetime import datetime, timezone

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.analyses.pipeline.aggregator import compute_metrics_hash, run_pipeline
from app.config import get_settings
from app.db.models import AnalysisRun, AnalysisStatus, Sample
from app.db.session import AsyncSessionLocal
from app.samples.service import load_sample_bytes

settings = get_settings()


async def get_next_job(db: AsyncSession) -> AnalysisRun | None:
    """
    Get the next queued job using FOR UPDATE SKIP LOCKED.
    
    This ensures safe concurrent worker execution.
    """
    result = await db.execute(
        select(AnalysisRun)
        .where(AnalysisRun.status == AnalysisStatus.QUEUED)
        .order_by(AnalysisRun.created_at)
        .limit(1)
        .with_for_update(skip_locked=True)
    )
    return result.scalar_one_or_none()


async def process_job(db: AsyncSession, job: AnalysisRun) -> None:
    """Process a single analysis job."""
    # Update status to running
    job.status = AnalysisStatus.RUNNING
    job.started_at = datetime.now(timezone.utc)
    await db.commit()
    
    try:
        # Load sample
        sample_result = await db.execute(
            select(Sample).where(Sample.id == job.sample_id)
        )
        sample = sample_result.scalar_one_or_none()
        
        if not sample:
            raise ValueError(f"Sample {job.sample_id} not found")
        
        # Load file bytes
        file_bytes = await load_sample_bytes(sample)
        
        # Run pipeline
        metrics = run_pipeline(
            data=file_bytes,
            sha256=sample.sha256,
            engine_version=settings.engine_version,
            parameters=job.parameters,
        )
        
        # Compute metrics hash
        metrics_hash = compute_metrics_hash(metrics)
        
        # Update job with results
        job.status = AnalysisStatus.DONE
        job.finished_at = datetime.now(timezone.utc)
        job.metrics = metrics
        job.metrics_hash = metrics_hash
        
        # Update sample PE info if available
        if metrics.get("pe", {}).get("is_pe"):
            sample.is_pe = True
            sample.pe_machine = metrics["pe"].get("machine")
            if metrics["pe"].get("timestamp"):
                sample.pe_timestamp = datetime.fromtimestamp(
                    metrics["pe"]["timestamp"], tz=timezone.utc
                )
        
        await db.commit()
        print(f"✓ Analysis {job.id} completed successfully")
        
    except Exception as e:
        # Update job with error
        job.status = AnalysisStatus.FAILED
        job.finished_at = datetime.now(timezone.utc)
        job.error_message = f"{type(e).__name__}: {str(e)}\n{traceback.format_exc()}"
        await db.commit()
        print(f"✗ Analysis {job.id} failed: {e}")


async def worker_loop() -> None:
    """Main worker loop that continuously polls for jobs."""
    print(f"🔧 Worker started (engine v{settings.engine_version})")
    print(f"   Polling interval: {settings.worker_poll_interval_seconds}s")
    
    while True:
        try:
            async with AsyncSessionLocal() as db:
                job = await get_next_job(db)
                
                if job:
                    print(f"→ Processing analysis {job.id}")
                    await process_job(db, job)
                else:
                    # No jobs, wait before polling again
                    await asyncio.sleep(settings.worker_poll_interval_seconds)
                    
        except Exception as e:
            print(f"✗ Worker error: {e}")
            await asyncio.sleep(settings.worker_poll_interval_seconds)


def run_worker() -> None:
    """Entry point for running the worker."""
    asyncio.run(worker_loop())


if __name__ == "__main__":
    run_worker()
