"""Service layer wrapping rebuild_pdf for web usage."""
from __future__ import annotations

from typing import Any

from src.rebuild_pdf import fit_font_size, rebuild_pdf, resolve_font

from backend.services.extract import build_span_id, load_document, save_document
from backend.services.jobs import JobPaths


def apply_text_edits(job: JobPaths, edits: list[dict[str, str]]) -> tuple[dict[str, Any], int]:
    """Apply a list of text edits to content.json and return the updated data + count."""
    data = load_document(job)
    edit_map = {edit["id"]: edit["text"] for edit in edits}
    updated = 0

    for page in data.get("pages", []):
        page_number = page["page"]
        for block_index, block in enumerate(page.get("text_blocks", [])):
            for line_index, line in enumerate(block.get("lines", [])):
                for span_index, span in enumerate(line.get("spans", [])):
                    span_id = build_span_id(page_number, block_index, line_index, span_index)
                    if span_id in edit_map and span.get("text") != edit_map[span_id]:
                        span["text"] = edit_map[span_id]
                        updated += 1

    save_document(job, data)
    return data, updated


def rebuild_job(job: JobPaths) -> str:
    """Rebuild the PDF from the (possibly edited) extracted directory."""
    return rebuild_pdf(str(job.extracted_dir), str(job.rebuilt_pdf))


def check_text_fit(job: JobPaths, span_id: str, text: str) -> dict[str, Any]:
    """Check whether a text edit fits the original span at original font size."""
    data = load_document(job)

    for page in data.get("pages", []):
        page_number = page["page"]
        for block_index, block in enumerate(page.get("text_blocks", [])):
            for line_index, line in enumerate(block.get("lines", [])):
                line_direction = line.get("dir", [1.0, 0.0])
                for span_index, span in enumerate(line.get("spans", [])):
                    current_id = build_span_id(page_number, block_index, line_index, span_index)
                    if current_id != span_id:
                        continue

                    original_size = float(span.get("size", 0))
                    fitted_size = fit_font_size(
                        text,
                        resolve_font(span.get("font", "helvetica")),
                        original_size,
                        span.get("bbox", []),
                        span.get("line_dir") or line_direction,
                    )
                    return {
                        "id": span_id,
                        "fits": fitted_size >= original_size - 0.01,
                        "original_size": original_size,
                        "fitted_size": fitted_size,
                    }

    raise ValueError(f"Span {span_id} not found")
