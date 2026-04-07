from __future__ import annotations

import shutil
from pathlib import Path
from uuid import uuid4

ALLOWED_EXTENSIONS = {".pdf"}


def ensure_directory(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    return path


def is_pdf_filename(filename: str) -> bool:
    return Path(filename).suffix.lower() in ALLOWED_EXTENSIONS


def generate_job_id() -> str:
    return uuid4().hex


def remove_directory(path: Path) -> None:
    if path.exists():
        shutil.rmtree(path)
