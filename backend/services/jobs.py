from __future__ import annotations

import shutil
from dataclasses import dataclass
from pathlib import Path

from backend.utils.file_utils import ensure_directory, generate_job_id


@dataclass(frozen=True)
class JobPaths:
    job_id: str
    root: Path
    original_pdf: Path
    extracted_dir: Path
    content_json: Path
    images_dir: Path
    rebuilt_pdf: Path
    previews_dir: Path


class JobManager:
    def __init__(self, jobs_root: Path) -> None:
        self.jobs_root = ensure_directory(jobs_root)

    def create_job(self) -> JobPaths:
        job_id = generate_job_id()
        root = ensure_directory(self.jobs_root / job_id)
        extracted_dir = ensure_directory(root / "extracted")
        images_dir = ensure_directory(extracted_dir / "images")
        previews_dir = ensure_directory(root / "previews")
        return JobPaths(
            job_id=job_id,
            root=root,
            original_pdf=root / "original.pdf",
            extracted_dir=extracted_dir,
            content_json=extracted_dir / "content.json",
            images_dir=images_dir,
            rebuilt_pdf=root / "rebuilt.pdf",
            previews_dir=previews_dir,
        )

    def get_job(self, job_id: str) -> JobPaths:
        root = self.jobs_root / job_id
        if not root.exists():
            raise FileNotFoundError(f"Job not found: {job_id}")
        extracted_dir = root / "extracted"
        return JobPaths(
            job_id=job_id,
            root=root,
            original_pdf=root / "original.pdf",
            extracted_dir=extracted_dir,
            content_json=extracted_dir / "content.json",
            images_dir=extracted_dir / "images",
            rebuilt_pdf=root / "rebuilt.pdf",
            previews_dir=root / "previews",
        )

    def cleanup_all_jobs(self) -> int:
        """Delete every job directory. Returns the number of jobs removed."""
        count = 0
        for child in self.jobs_root.iterdir():
            if child.is_dir():
                shutil.rmtree(child)
                count += 1
        return count
