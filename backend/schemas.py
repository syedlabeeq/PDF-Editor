from __future__ import annotations

from typing import List

from pydantic import BaseModel, Field


class SpanModel(BaseModel):
    id: str
    page: int
    text: str
    bbox: List[float]
    font: str
    size: float
    color: int
    origin: List[float]
    line_dir: List[float] = Field(default_factory=lambda: [1.0, 0.0])
    line_wmode: int = 0


class PageModel(BaseModel):
    page: int
    width: float
    height: float
    rotation: int = 0
    preview_url: str
    spans: List[SpanModel] = Field(default_factory=list)


class DocumentMetaModel(BaseModel):
    source: str
    page_count: int


class ExtractResponseModel(BaseModel):
    job_id: str
    pages: List[PageModel]
    meta: DocumentMetaModel


class TextEditModel(BaseModel):
    id: str
    text: str


class TextFitCheckRequestModel(BaseModel):
    id: str
    text: str


class TextFitCheckResponseModel(BaseModel):
    id: str
    fits: bool
    original_size: float
    fitted_size: float


class TextUpdateRequestModel(BaseModel):
    edits: List[TextEditModel]


class TextUpdateResponseModel(BaseModel):
    job_id: str
    updated: int
    pages: List[PageModel]


class RebuildResponseModel(BaseModel):
    job_id: str
    download_url: str
