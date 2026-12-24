"""FastAPI CPU-only control plane for Code2Audio on Google Cloud Run.

Separates public portfolio traffic & /health probes from scale-to-zero NVIDIA L4 GPU Jobs:
- Public routes: /health, /sample, /sample/audio, read-only sanitized /jobs queue overview
- Owner-gated routes (passphrase -> HMAC bearer token): /jobs/upload-url, POST /jobs, /jobs/{id}/download
"""

from __future__ import annotations

import logging
import os
import secrets
from pathlib import Path
from typing import Optional, Union

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from code2audio import __version__
from code2audio.cloud.auth import StudioAuthManager, VerifiedSession
from code2audio.cloud.dispatcher import (
    CloudRunJobsDispatcher,
    JobDispatcher,
    LocalSimulatedDispatcher,
)
from code2audio.cloud.models import (
    CreateJobRequest,
    DownloadUrlResponse,
    JobRecord,
    PublicJobSummary,
    UnlockRequest,
    UnlockResponse,
    UploadUrlRequest,
    UploadUrlResponse,
)
from code2audio.cloud.sample import get_sample_audio_path, load_sample_excerpt
from code2audio.cloud.storage import GCSStorageBackend, LocalStorageBackend, StorageBackend
from code2audio.utils.workspace import slugify_book_name

logger = logging.getLogger(__name__)

ACTIVE_JOB_STATES = {
    "queued",
    "provisioning_gpu",
    "parsing",
    "chunking",
    "narrating",
    "synthesizing",
    "packaging",
}

ALLOWED_GEMINI_MODELS = {
    "gemini-2.5-flash",
    "gemini-2.5-pro",
    "gemini-2.5-flash-lite",
}


def _extract_client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for", "")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def _extract_bearer(authorization: Optional[str]) -> Optional[str]:
    if not authorization:
        return None
    parts = authorization.strip().split(" ", 1)
    if len(parts) == 2 and parts[0].lower() == "bearer":
        return parts[1].strip()
    return None


def _to_public_summary(job: JobRecord) -> PublicJobSummary:
    return PublicJobSummary(
        job_id=job.job_id,
        book_label=f"PDF Job #{job.job_id[-6:]}",
        state=job.state,
        progress_percent=job.progress_percent,
        current_detail=job.current_detail,
        mode=job.options.mode,
        gemini_model=job.options.gemini_model,
        gpu_accelerator=job.gpu_accelerator,
        total_duration_ms=job.total_duration_ms,
        chapter_count=len(job.chapters),
        created_at=job.created_at,
        updated_at=job.updated_at,
        completed_at=job.completed_at,
    )


def _default_storage() -> StorageBackend:
    bucket = os.environ.get("CODE2AUDIO_BUCKET", "").strip()
    if bucket:
        return GCSStorageBackend(bucket)
    data_dir = Path(os.environ.get("CODE2AUDIO_DATA_DIR", "/tmp/code2audio-data"))
    return LocalStorageBackend(data_dir)


def _default_dispatcher(storage: StorageBackend) -> JobDispatcher:
    mode = os.environ.get("CODE2AUDIO_DISPATCHER", "").strip().lower()
    if mode == "cloudrun" or (
        not mode and os.environ.get("CODE2AUDIO_BUCKET", "").strip()
    ):
        return CloudRunJobsDispatcher()
    delay = float(os.environ.get("CODE2AUDIO_LOCAL_SIM_DELAY", "0.7"))
    return LocalSimulatedDispatcher(storage, step_delay_seconds=delay, run_async=True)


def create_app(
    *,
    storage: Optional[StorageBackend] = None,
    dispatcher: Optional[JobDispatcher] = None,
    auth_manager: Optional[StudioAuthManager] = None,
    max_active_jobs: Optional[int] = None,
) -> FastAPI:
    """Create and wire the FastAPI control-plane application."""
    store = storage or _default_storage()
    disp = dispatcher or _default_dispatcher(store)
    auth = auth_manager or StudioAuthManager(
        ttl_seconds=int(os.environ.get("STUDIO_SESSION_TTL_SECONDS", "7200")),
    )
    max_concurrent = (
        max_active_jobs
        if max_active_jobs is not None
        else int(os.environ.get("CODE2AUDIO_MAX_ACTIVE_JOBS", "2"))
    )

    api = FastAPI(
        title="Code2Audio Control Plane API",
        version=__version__,
        description=(
            "Lightweight CPU-only control plane for Code2Audio. Serves the public interactive "
            "technical excerpt and orchestrates passphrase-gated NVIDIA L4 Cloud Run GPU Jobs."
        ),
    )

    api.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    def _optional_session(
        authorization: Optional[str] = Header(default=None),
    ) -> Optional[VerifiedSession]:
        return auth.verify_token(_extract_bearer(authorization))

    def _require_session(
        authorization: Optional[str] = Header(default=None),
    ) -> VerifiedSession:
        session = auth.verify_token(_extract_bearer(authorization))
        if session is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Studio is locked. Enter the owner passphrase to unlock GPU job submission.",
            )
        return session

    def _active_job_count() -> int:
        return sum(1 for j in store.list_jobs(limit=50) if j.state in ACTIVE_JOB_STATES)

    def _public_base_url(request: Request) -> str:
        override = os.environ.get("CODE2AUDIO_PUBLIC_BASE_URL", "").strip()
        if override:
            return override.rstrip("/")
        return str(request.base_url).rstrip("/")

    @api.get("/health")
    def health() -> dict[str, object]:
        return {
            "status": "ok",
            "service": "code2audio-api",
            "version": __version__,
            "storage": store.backend_name,
            "dispatcher": disp.dispatcher_name,
            "gpu_job_configured": disp.is_gpu_configured,
            "studio_auth_configured": auth.is_configured,
            "default_gemini_model": "gemini-2.5-flash",
            "active_jobs": _active_job_count(),
            "max_active_jobs": max_concurrent,
        }

    @api.get("/sample")
    def get_sample(request: Request) -> dict[str, object]:
        excerpt = dict(load_sample_excerpt())
        excerpt["audio_url"] = f"{_public_base_url(request)}/sample/audio"
        return excerpt

    @api.get("/sample/audio")
    def get_sample_audio() -> FileResponse:
        wav_path = get_sample_audio_path()
        if not wav_path.exists():
            raise HTTPException(status_code=404, detail="Sample audio asset not found.")
        return FileResponse(
            path=str(wav_path),
            media_type="audio/wav",
            filename="code2audio_sample_excerpt.wav",
        )

    @api.post("/auth/unlock", response_model=UnlockResponse)
    def unlock_studio(body: UnlockRequest, request: Request) -> UnlockResponse:
        if not auth.is_configured:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Studio passphrase is not configured on this server.",
            )
        client_ip = _extract_client_ip(request)
        if auth.rate_limiter.is_limited(client_ip):
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many failed unlock attempts. Please try again in 15 minutes.",
            )

        if not auth.verify_passphrase(body.passphrase):
            auth.rate_limiter.record_failure(client_ip)
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid studio passphrase.",
            )

        auth.rate_limiter.clear(client_ip)
        token, session = auth.issue_token()
        return UnlockResponse(
            token=token,
            expires_at=session.expires_at_iso,
            ttl_seconds=auth.ttl_seconds,
        )

    @api.get("/auth/status")
    def auth_status(
        session: Optional[VerifiedSession] = Depends(_optional_session),
    ) -> dict[str, object]:
        return {
            "authenticated": session is not None,
            "configured": auth.is_configured,
            "expires_at": session.expires_at_iso if session else None,
        }

    @api.post("/jobs/upload-url", response_model=UploadUrlResponse)
    def create_upload_url(
        body: UploadUrlRequest,
        request: Request,
        _session: VerifiedSession = Depends(_require_session),
    ) -> UploadUrlResponse:
        clean_name = Path(body.filename).name
        if not clean_name.lower().endswith(".pdf"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only .pdf files are supported.",
            )
        if _active_job_count() >= max_concurrent:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=(
                    f"Maximum concurrent GPU jobs ({max_concurrent}) already active. "
                    "Wait for an active job to finish to protect your GPU credits."
                ),
            )

        job_id = f"c2a_{secrets.token_hex(6)}"
        book_slug = slugify_book_name(clean_name)
        upload_url, required_headers = store.generate_upload_url(
            job_id=job_id,
            content_type="application/pdf",
            api_base_url=_public_base_url(request),
            expires_in_seconds=900,
        )

        # Persist initial awaiting_upload record so local upload and enqueue can verify ownership
        initial = JobRecord(
            job_id=job_id,
            filename=clean_name,
            book_slug=book_slug,
            file_size_bytes=body.file_size_bytes,
            state="awaiting_upload",
            progress_percent=0,
            current_detail="Awaiting direct PDF upload...",
            gpu_accelerator="nvidia-l4" if disp.is_gpu_configured else "local-cpu-sim",
        )
        store.save_job(initial)

        return UploadUrlResponse(
            job_id=job_id,
            book_slug=book_slug,
            upload_url=upload_url,
            required_headers=required_headers,
            expires_in_seconds=900,
        )

    @api.put("/jobs/{job_id}/upload-local")
    async def upload_local_pdf(
        job_id: str,
        request: Request,
        _session: VerifiedSession = Depends(_require_session),
    ) -> dict[str, object]:
        if not isinstance(store, LocalStorageBackend):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Direct local upload is only enabled in local storage mode; use the GCS signed URL.",
            )
        job = store.load_job(job_id)
        if job is None:
            raise HTTPException(status_code=404, detail="Job not found.")
        payload = await request.body()
        if not payload:
            raise HTTPException(status_code=400, detail="Empty PDF upload.")
        written = store.write_local_upload(job_id, payload)
        job.file_size_bytes = written
        job.current_detail = "PDF uploaded locally; ready to enqueue."
        store.save_job(job)
        return {"job_id": job_id, "bytes_written": written}

    @api.post("/jobs", response_model=JobRecord, status_code=status.HTTP_202_ACCEPTED)
    def enqueue_job(
        body: CreateJobRequest,
        _session: VerifiedSession = Depends(_require_session),
    ) -> JobRecord:
        if body.options.gemini_model not in ALLOWED_GEMINI_MODELS:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported Gemini model. Choose one of: {sorted(ALLOWED_GEMINI_MODELS)}",
            )

        if _active_job_count() >= max_concurrent:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Maximum concurrent GPU jobs ({max_concurrent}) already active.",
            )

        if not store.input_pdf_exists(body.job_id):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Uploaded PDF not found in storage. Complete the upload before enqueueing.",
            )

        clean_name = Path(body.filename).name
        existing = store.load_job(body.job_id)
        if existing and existing.state in ACTIVE_JOB_STATES:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Job has already been enqueued.",
            )

        job = JobRecord(
            job_id=body.job_id,
            filename=clean_name,
            book_slug=slugify_book_name(clean_name),
            file_size_bytes=body.file_size_bytes or (existing.file_size_bytes if existing else 0),
            state="queued",
            progress_percent=2,
            current_detail="Queued — provisioning Cloud Run NVIDIA L4 GPU Job...",
            options=body.options,
            gpu_accelerator="nvidia-l4" if disp.is_gpu_configured else "local-cpu-sim",
        )
        store.save_job(job)

        try:
            result = disp.dispatch(job)
        except Exception as exc:
            job.state = "failed"
            job.error = f"GPU dispatch failed: {exc}"
            job.current_detail = job.error
            store.save_job(job)
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Failed to provision GPU job: {exc}",
            ) from exc

        latest = store.load_job(job.job_id) or job
        latest.execution_name = result.execution_name
        latest.gpu_accelerator = result.accelerator
        if latest.state == "queued":
            latest.state = "provisioning_gpu"
            latest.progress_percent = 5
            latest.current_detail = f"GPU Job provisioned ({result.accelerator}) — booting worker..."
        store.save_job(latest)
        return latest

    @api.get("/jobs")
    def list_jobs(
        limit: int = Query(default=15, ge=1, le=50),
        session: Optional[VerifiedSession] = Depends(_optional_session),
    ) -> dict[str, object]:
        jobs = [j for j in store.list_jobs(limit=limit) if j.state != "awaiting_upload"]
        if session is not None:
            return {
                "authenticated": True,
                "active_jobs": sum(1 for j in jobs if j.state in ACTIVE_JOB_STATES),
                "max_active_jobs": max_concurrent,
                "jobs": [j.model_dump() for j in jobs],
            }
        return {
            "authenticated": False,
            "active_jobs": sum(1 for j in jobs if j.state in ACTIVE_JOB_STATES),
            "max_active_jobs": max_concurrent,
            "jobs": [_to_public_summary(j).model_dump() for j in jobs],
        }

    @api.get("/jobs/{job_id}", response_model=Union[JobRecord, PublicJobSummary])
    def get_job(
        job_id: str,
        session: Optional[VerifiedSession] = Depends(_optional_session),
    ) -> Union[JobRecord, PublicJobSummary]:
        job = store.load_job(job_id)
        if job is None:
            raise HTTPException(status_code=404, detail="Job not found.")
        if session is not None:
            return job
        return _to_public_summary(job)

    @api.get("/jobs/{job_id}/download", response_model=DownloadUrlResponse)
    def get_download_url(
        job_id: str,
        request: Request,
        authorization: Optional[str] = Header(default=None),
        _session: VerifiedSession = Depends(_require_session),
    ) -> DownloadUrlResponse:
        job = store.load_job(job_id)
        if job is None:
            raise HTTPException(status_code=404, detail="Job not found.")
        if job.state != "completed" or not job.output_filename:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Audiobook is not ready for download yet.",
            )

        url = store.generate_download_url(
            job_id=job_id,
            output_filename=job.output_filename,
            api_base_url=_public_base_url(request),
            expires_in_seconds=3600,
        )
        # In local storage mode, append the signed session token so browser <a href> / <audio src> works
        if isinstance(store, LocalStorageBackend):
            token = _extract_bearer(authorization) or ""
            url = f"{url}?token={token}"

        return DownloadUrlResponse(
            job_id=job_id,
            filename=job.output_filename,
            download_url=url,
            size_bytes=job.output_size_bytes,
            expires_in_seconds=3600,
        )

    @api.get("/jobs/{job_id}/file")
    def download_local_file(
        job_id: str,
        token: Optional[str] = Query(default=None),
        authorization: Optional[str] = Header(default=None),
    ) -> FileResponse:
        if not isinstance(store, LocalStorageBackend):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Use /jobs/{job_id}/download for GCS signed download URLs.",
            )
        bearer = _extract_bearer(authorization) or token
        if auth.verify_token(bearer) is None:
            raise HTTPException(status_code=401, detail="Unauthorized.")
        job = store.load_job(job_id)
        if job is None or not job.output_filename:
            raise HTTPException(status_code=404, detail="Output file not found.")
        file_path = store.output_file_path(job_id, job.output_filename)
        if not file_path.exists():
            raise HTTPException(status_code=404, detail="Output artifact missing on disk.")
        media = "audio/mp4" if job.output_filename.endswith(".m4b") else "audio/wav"
        return FileResponse(path=str(file_path), media_type=media, filename=job.output_filename)

    return api


app = create_app()
