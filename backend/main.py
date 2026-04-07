from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from backend.api.pdf import router as pdf_router
from backend.services.jobs import JobManager

BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"
JOBS_DIR = BASE_DIR / "jobs"

_job_manager = JobManager(JOBS_DIR)


@asynccontextmanager
async def lifespan(application: FastAPI):
    # Startup: clean leftover jobs from previous runs
    removed = _job_manager.cleanup_all_jobs()
    if removed:
        print(f"Startup cleanup: removed {removed} stale job(s).")
    yield
    # Shutdown (CTRL+C): delete all jobs
    removed = _job_manager.cleanup_all_jobs()
    print(f"Shutdown cleanup: removed {removed} job(s).")


app = FastAPI(title="PDF Editor v0.1", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


app.include_router(pdf_router, prefix="/api/pdf", tags=["pdf"])
app.mount("/jobs", StaticFiles(directory=JOBS_DIR), name="jobs")
# Catch-all static mount MUST be last so it doesn't shadow API routes
app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
