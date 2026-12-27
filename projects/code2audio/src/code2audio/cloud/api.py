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
    DisabledGPUDispatcher,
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
from code2audio.cloud.storage import (
    GCSStorageBackend,
    LocalStorageBackend,
    MAX_UPLOAD_BYTES,
    StorageBackend,
    validate_job_id,
)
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


DEFAULT_CORS_ORIGINS = [
    "https://host-app-924816119236.us-central1.run.app",
    "http://localhost:3000",
    "http://127.0.0.1:3000",
]


def _parse_cors_origins() -> list[str]:
    raw = os.environ.get("CORS_ORIGINS", "").strip()
    if not raw:
        return list(DEFAULT_CORS_ORIGINS)
    origins = [origin.strip().rstrip("/") for origin in raw.split(",") if origin.strip()]
    return origins or list(DEFAULT_CORS_ORIGINS)


def _extract_client_ip(request: Request) -> str:
    """Extract proxy-appended client IP (rightmost X-Forwarded-For entry on Cloud Run GFE)."""
    forwarded = request.headers.get("x-forwarded-for", "")
    if forwarded:
        parts = [part.strip() for part in forwarded.split(",") if part.strip()]
        if parts:
            return parts[-1]
    return request.client.host if request.client else "unknown"


def _validate_job_id_or_400(job_id: str) -> str:
    try:
        return validate_job_id(job_id)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid job identifier.",
        ) from exc


def _extract_bearer(authorization: Optional[str]) -> Optional[str]:
    if not authorization:
        return None
    parts = authorization.strip().split(" ", 1)
    if len(parts) == 2 and parts[0].lower() == "bearer":
        return parts[1].strip()
    return None


def _to_public_summary(job: JobRecord) -> PublicJobSummary:
    public_detail = (
        "Job failed — unlock studio for diagnostic details."
        if job.state == "failed"
        else job.current_detail
    )
    return PublicJobSummary(
        job_id=job.job_id,
        book_label=f"PDF Job #{job.job_id[-6:]}",
        state=job.state,
        progress_percent=job.progress_percent,
        current_detail=public_detail,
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
    if mode in ("disabled", "none", "off"):
        return DisabledGPUDispatcher()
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
        allow_origins=_parse_cors_origins(),
        allow_credentials=False,
        allow_methods=["GET", "POST", "PUT", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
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

    def _safe_list_jobs(limit: int) -> tuple[list[JobRecord], bool]:
        try:
            return store.list_jobs(limit=limit), True
        except Exception as exc:
            logger.warning("Job storage unavailable during list_jobs: %s", exc)
            return [], False

    def _active_job_count() -> int:
        jobs, _ = _safe_list_jobs(50)
        return sum(1 for j in jobs if j.state in ACTIVE_JOB_STATES)

    def _public_base_url(request: Request) -> str:
        override = os.environ.get("CODE2AUDIO_PUBLIC_BASE_URL", "").strip()
        if override:
            return override.rstrip("/")
        return str(request.base_url).rstrip("/")

    @api.get("/health")
    def health() -> dict[str, object]:
        jobs, storage_ok = _safe_list_jobs(50)
        return {
            "status": "ok",
            "service": "code2audio-api",
            "version": __version__,
            "storage": store.backend_name,
            "storage_ready": storage_ok,
            "dispatcher": disp.dispatcher_name,
            "gpu_job_configured": disp.is_gpu_configured,
            "studio_auth_configured": auth.is_configured,
            "default_gemini_model": "gemini-2.5-flash",
            "active_jobs": sum(1 for j in jobs if j.state in ACTIVE_JOB_STATES),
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
        if disp.dispatcher_name == "gpu-disabled":
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=(
                    "Live GPU job processing is currently disabled on this deployment. "
                    "The public audio excerpt demo remains available."
                ),
            )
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
        job_id = _validate_job_id_or_400(job_id)
        if not isinstance(store, LocalStorageBackend):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Direct local upload is only enabled in local storage mode; use the GCS signed URL.",
            )
        job = store.load_job(job_id)
        if job is None:
            raise HTTPException(status_code=404, detail="Job not found.")
        if job.state != "awaiting_upload":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Job is no longer accepting uploads.",
            )
        chunks: list[bytes] = []
        total_size = 0
        async for part in request.stream():
            total_size += len(part)
            if total_size > MAX_UPLOAD_BYTES:
                raise HTTPException(
                    status_code=status.HTTP_413_CONTENT_TOO_LARGE,
                    detail=f"Uploaded PDF exceeds maximum size ({MAX_UPLOAD_BYTES} bytes).",
                )
            chunks.append(part)
        payload = b"".join(chunks)
        if not payload:
            raise HTTPException(status_code=400, detail="Empty PDF upload.")
        if not payload.startswith(b"%PDF-"):
            raise HTTPException(status_code=400, detail="Uploaded file is not a valid PDF.")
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
        if disp.dispatcher_name == "gpu-disabled":
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=(
                    "Live GPU job processing is currently disabled on this deployment. "
                    "The public audio excerpt demo remains available."
                ),
            )
        job_id = _validate_job_id_or_400(body.job_id)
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

        existing = store.load_job(job_id)
        if existing is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Job not found. Request an upload URL before enqueueing.",
            )
        if existing.state != "awaiting_upload":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Job has already been enqueued or completed.",
            )

        try:
            verified_size = store.validate_uploaded_pdf(job_id, max_bytes=MAX_UPLOAD_BYTES)
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(exc),
            ) from exc

        clean_name = Path(body.filename).name
        job = JobRecord(
            job_id=job_id,
            filename=clean_name,
            book_slug=slugify_book_name(clean_name),
            file_size_bytes=verified_size,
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
            logger.exception("GPU dispatch failed for job %s", job.job_id)
            job.state = "failed"
            job.error = f"GPU dispatch failed: {type(exc).__name__}"
            job.current_detail = "GPU dispatch failed."
            store.save_job(job)
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Failed to provision GPU job. Check server logs for details.",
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
        raw_jobs, _storage_ok = _safe_list_jobs(limit)
        jobs = [j for j in raw_jobs if j.state != "awaiting_upload"]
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
        job_id = _validate_job_id_or_400(job_id)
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
        job_id = _validate_job_id_or_400(job_id)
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
        job_id = _validate_job_id_or_400(job_id)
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
