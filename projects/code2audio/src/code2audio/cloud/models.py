"""Pydantic schemas for the Code2Audio Cloud Run control plane and GPU worker."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Literal, Optional

from pydantic import BaseModel, Field

from code2audio.config import SignpostMode

JobMode = Literal["preview", "full"]
JobState = Literal[
    "awaiting_upload",
    "queued",
    "provisioning_gpu",
    "parsing",
    "chunking",
    "narrating",
    "synthesizing",
    "packaging",
    "completed",
    "failed",
]

PIPELINE_STAGES = ("parse", "chunk", "narrate", "synth", "build")


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


AllowedVoice = Literal[
    "af_heart",
    "af_bella",
    "bf_emma",
    "am_adam",
    "am_michael",
    "bm_george",
]
AllowedBitrate = Literal["48k", "64k", "96k", "128k"]


class JobOptions(BaseModel):
    """User-configurable pipeline options for an audiobook conversion job."""

    mode: JobMode = "preview"
    preview_chapters: int = Field(default=1, ge=1, le=5)
    preview_max_code: int = Field(default=5, ge=1, le=25)
    gemini_model: str = "gemini-2.5-flash"
    voice: AllowedVoice = "af_heart"
    code_voice: AllowedVoice = "am_adam"
    signpost_mode: SignpostMode = "both"
    extract_figures: bool = False
    do_ocr: bool = False
    bitrate: AllowedBitrate = "64k"
    title: Optional[str] = Field(default=None, max_length=200)
    author: Optional[str] = Field(default=None, max_length=120)


class StageSnapshot(BaseModel):
    """Per-stage status and progress counters persisted to status.json."""

    status: Literal["pending", "running", "completed", "failed"] = "pending"
    completed_items: int = 0
    total_items: int = 0
    detail: str = ""
    started_at: Optional[str] = None
    completed_at: Optional[str] = None


class ChapterMarker(BaseModel):
    chapter_index: int
    title: str
    start_ms: int
    end_ms: int


class JobRecord(BaseModel):
    """Canonical job state persisted in GCS/local storage as jobs/<job_id>/status.json."""

    job_id: str
    filename: str
    book_slug: str
    file_size_bytes: int = 0
    state: JobState = "queued"
    progress_percent: int = Field(default=0, ge=0, le=100)
    current_detail: str = "Queued for Cloud Run L4 GPU execution"
    options: JobOptions = Field(default_factory=JobOptions)
    stages: dict[str, StageSnapshot] = Field(
        default_factory=lambda: {name: StageSnapshot() for name in PIPELINE_STAGES}
    )
    execution_name: Optional[str] = None
    gpu_accelerator: str = "nvidia-l4"
    chunk_counts: dict[str, int] = Field(default_factory=dict)
    chapters: list[ChapterMarker] = Field(default_factory=list)
    total_duration_ms: int = 0
    output_filename: Optional[str] = None
    output_size_bytes: int = 0
    error: Optional[str] = None
    created_at: str = Field(default_factory=utc_now_iso)
    updated_at: str = Field(default_factory=utc_now_iso)
    completed_at: Optional[str] = None

    def touch(self) -> None:
        self.updated_at = utc_now_iso()


class PublicJobSummary(BaseModel):
    """Sanitized job summary visible to unauthenticated portfolio visitors."""

    job_id: str
    book_label: str
    state: JobState
    progress_percent: int
    current_detail: str
    mode: JobMode
    gemini_model: str
    gpu_accelerator: str
    total_duration_ms: int
    chapter_count: int
    created_at: str
    updated_at: str
    completed_at: Optional[str] = None


class UnlockRequest(BaseModel):
    passphrase: str = Field(min_length=1, max_length=256)


class UnlockResponse(BaseModel):
    token: str
    expires_at: str
    ttl_seconds: int


class UploadUrlRequest(BaseModel):
    filename: str = Field(min_length=1, max_length=240)
    content_type: str = "application/pdf"
    file_size_bytes: int = Field(ge=1, le=250 * 1024 * 1024)


class UploadUrlResponse(BaseModel):
    job_id: str
    book_slug: str
    upload_url: str
    upload_method: Literal["PUT"] = "PUT"
    required_headers: dict[str, str] = Field(default_factory=dict)
    expires_in_seconds: int = 900


class CreateJobRequest(BaseModel):
    job_id: str = Field(min_length=6, max_length=64, pattern=r"^[A-Za-z0-9_-]+$")
    filename: str = Field(min_length=1, max_length=240)
    file_size_bytes: int = Field(default=0, ge=0, le=250 * 1024 * 1024)
    options: JobOptions = Field(default_factory=JobOptions)


class DownloadUrlResponse(BaseModel):
    job_id: str
    filename: str
    download_url: str
    size_bytes: int
    expires_in_seconds: int
