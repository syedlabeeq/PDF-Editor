"""FastAPI routes for PDF upload, extraction, editing, rebuild, and download."""
from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import FileResponse

from backend.schemas import (
    ExtractResponseModel,
    RebuildResponseModel,
    TextFitCheckRequestModel,
    TextFitCheckResponseModel,
    TextUpdateRequestModel,
    TextUpdateResponseModel,
)
from backend.services.extract import extract_job, flatten_document, load_document, render_page_preview
from backend.services.jobs import JobManager
from backend.services.rebuild import apply_text_edits, check_text_fit, rebuild_job
from backend.utils.file_utils import is_pdf_filename

BASE_DIR = Path(__file__).resolve().parents[2]
job_manager = JobManager(BASE_DIR / "jobs")
router = APIRouter()


@router.post("/extract", response_model=ExtractResponseModel)
async def extract_pdf(file: UploadFile = File(...)) -> dict:
    """Upload a PDF, extract content, and return structured page/span data."""
    if not file.filename or not is_pdf_filename(file.filename):
        raise HTTPException(status_code=400, detail="Only PDF uploads are supported.")

    job = job_manager.create_job()
    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    job.original_pdf.write_bytes(content)
    try:
        data = extract_job(job)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Extraction failed: {exc}") from exc
    return flatten_document(data, job.job_id)


@router.get("/job/{job_id}", response_model=ExtractResponseModel)
def get_job(job_id: str) -> dict:
    """Return the current extracted document state for a job."""
    try:
        job = job_manager.get_job(job_id)
        data = load_document(job)
        return flatten_document(data, job.job_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.patch("/job/{job_id}/text", response_model=TextUpdateResponseModel)
def update_text(job_id: str, payload: TextUpdateRequestModel) -> dict:
    """Apply text edits to extracted spans."""
    try:
        job = job_manager.get_job(job_id)
        data, updated = apply_text_edits(job, [edit.model_dump() for edit in payload.edits])
        flattened = flatten_document(data, job.job_id)
        return {"job_id": job.job_id, "updated": updated, "pages": flattened["pages"]}
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/job/{job_id}/fit-check", response_model=TextFitCheckResponseModel)
def fit_check(job_id: str, payload: TextFitCheckRequestModel) -> dict:
    """Return whether edited text fits the selected span at original size."""
    try:
        job = job_manager.get_job(job_id)
        return check_text_fit(job, payload.id, payload.text)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/job/{job_id}/rebuild", response_model=RebuildResponseModel)
def rebuild(job_id: str, payload: TextUpdateRequestModel) -> dict:
    """Apply any final edits, rebuild the PDF, and return a download URL."""
    try:
        job = job_manager.get_job(job_id)
        if payload.edits:
            apply_text_edits(job, [edit.model_dump() for edit in payload.edits])
        rebuild_job(job)
        return {"job_id": job.job_id, "download_url": f"/api/pdf/job/{job.job_id}/download"}
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Rebuild failed: {exc}") from exc


@router.get("/job/{job_id}/download")
def download_pdf(job_id: str) -> FileResponse:
    """Download the rebuilt PDF."""
    try:
        job = job_manager.get_job(job_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    if not job.rebuilt_pdf.exists():
        raise HTTPException(status_code=404, detail="Rebuilt PDF not found. Run rebuild first.")
    return FileResponse(job.rebuilt_pdf, media_type="application/pdf", filename=f"{job_id}.pdf")


@router.get("/preview/{job_id}/{page_number}")
def preview_page(job_id: str, page_number: int) -> FileResponse:
    """Return a PNG preview of a specific page."""
    try:
        job = job_manager.get_job(job_id)
        preview_path = render_page_preview(job, page_number)
        return FileResponse(preview_path, media_type="image/png")
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except IndexError:
        raise HTTPException(status_code=404, detail=f"Page {page_number} not found.")
