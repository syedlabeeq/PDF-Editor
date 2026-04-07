"""Service layer wrapping extract_pdf_full for web usage."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import fitz

from src.extract_pdf_full import extract_pdf_full

from backend.services.jobs import JobPaths


def build_span_id(page_number: int, block_index: int, line_index: int, span_index: int) -> str:
    """Create a deterministic span identifier."""
    return f"p{page_number}-b{block_index}-l{line_index}-s{span_index}"


def load_document(job: JobPaths) -> dict[str, Any]:
    """Read the extracted content.json for a job."""
    if not job.content_json.exists():
        raise FileNotFoundError(f"Missing content.json for job {job.job_id}")
    return json.loads(job.content_json.read_text(encoding="utf-8"))


def save_document(job: JobPaths, data: dict[str, Any]) -> None:
    """Write back the (possibly edited) content.json."""
    job.content_json.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def extract_job(job: JobPaths) -> dict[str, Any]:
    """Run extraction on the uploaded PDF and return the parsed document."""
    extract_pdf_full(str(job.original_pdf), str(job.extracted_dir))
    return load_document(job)


def flatten_document(data: dict[str, Any], job_id: str) -> dict[str, Any]:
    """Convert nested content.json into a flat page→spans structure for the frontend."""
    pages: list[dict[str, Any]] = []
    for page in data.get("pages", []):
        page_number = page["page"]
        spans: list[dict[str, Any]] = []
        for block_index, block in enumerate(page.get("text_blocks", [])):
            for line_index, line in enumerate(block.get("lines", [])):
                for span_index, span in enumerate(line.get("spans", [])):
                    spans.append(
                        {
                            "id": build_span_id(page_number, block_index, line_index, span_index),
                            "page": page_number,
                            "text": span.get("text", ""),
                            "bbox": span.get("bbox", []),
                            "font": span.get("font", ""),
                            "size": span.get("size", 0),
                            "color": span.get("color", 0),
                            "origin": span.get("origin", span.get("bbox", [])[:2]),
                            "line_dir": line.get("dir", [1, 0]),
                            "line_wmode": line.get("wmode", 0),
                        }
                    )
        pages.append(
            {
                "page": page_number,
                "width": page["width"],
                "height": page["height"],
                "rotation": page.get("rotation", 0),
                "preview_url": f"/api/pdf/preview/{job_id}/{page_number}",
                "spans": spans,
            }
        )
    return {
        "job_id": job_id,
        "pages": pages,
        "meta": {
            "source": data.get("source", ""),
            "page_count": data.get("page_count", len(pages)),
        },
    }


def render_page_preview(job: JobPaths, page_number: int, scale: float = 2.0) -> Path:
    """Render a PDF page to a PNG preview image."""
    preview_path = job.previews_dir / f"page_{page_number}.png"
    if preview_path.exists():
        return preview_path

    with fitz.open(str(job.original_pdf)) as doc:
        page = doc.load_page(page_number - 1)
        pix = page.get_pixmap(matrix=fitz.Matrix(scale, scale), alpha=False)
        pix.save(str(preview_path))
    return preview_path
