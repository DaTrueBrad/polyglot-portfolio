"""Storage backends for Code2Audio jobs (Google Cloud Storage + Local filesystem)."""

from __future__ import annotations

import logging
import os
import shutil
from datetime import timedelta
from pathlib import Path
from typing import Optional, Protocol

from code2audio.cloud.models import JobRecord
from code2audio.utils.workspace import write_text_atomic

logger = logging.getLogger(__name__)


class StorageBackend(Protocol):
    """Abstract storage layer shared by the CPU API and GPU Job worker."""

    backend_name: str

    def save_job(self, job: JobRecord) -> None: ...

    def load_job(self, job_id: str) -> Optional[JobRecord]: ...

    def list_jobs(self, limit: int = 20) -> list[JobRecord]: ...

    def input_pdf_exists(self, job_id: str) -> bool: ...

    def generate_upload_url(
        self,
        *,
        job_id: str,
        content_type: str,
        api_base_url: str,
        expires_in_seconds: int = 900,
    ) -> tuple[str, dict[str, str]]: ...

    def generate_download_url(
        self,
        *,
        job_id: str,
        output_filename: str,
        api_base_url: str,
        expires_in_seconds: int = 3600,
    ) -> str: ...

    def download_input_pdf(self, job_id: str, dest: Path) -> Path: ...

    def upload_output_file(self, job_id: str, output_filename: str, local_path: Path) -> int: ...

    def sync_workspace_down(self, job_id: str, workspace_dir: Path) -> None: ...

    def sync_workspace_up(self, job_id: str, workspace_dir: Path) -> None: ...


class LocalStorageBackend:
    """Filesystem-backed job storage for local Docker Compose and pytest."""

    backend_name = "local"

    def __init__(self, root_dir: Path) -> None:
        self.root = Path(root_dir).resolve()
        self.jobs_dir = self.root / "jobs"
        self.jobs_dir.mkdir(parents=True, exist_ok=True)

    def _job_dir(self, job_id: str) -> Path:
        safe = "".join(ch for ch in job_id if ch.isalnum() or ch in ("-", "_"))
        if not safe or safe != job_id:
            raise ValueError(f"Invalid job_id: {job_id!r}")
        return self.jobs_dir / safe

    def input_pdf_path(self, job_id: str) -> Path:
        return self._job_dir(job_id) / "input.pdf"

    def output_file_path(self, job_id: str, output_filename: str) -> Path:
        safe_name = Path(output_filename).name
        return self._job_dir(job_id) / "output" / safe_name

    def save_job(self, job: JobRecord) -> None:
        job.touch()
        status_path = self._job_dir(job.job_id) / "status.json"
        write_text_atomic(status_path, job.model_dump_json(indent=2) + "\n")

    def load_job(self, job_id: str) -> Optional[JobRecord]:
        status_path = self._job_dir(job_id) / "status.json"
        if not status_path.exists():
            return None
        return JobRecord.model_validate_json(status_path.read_text(encoding="utf-8"))

    def list_jobs(self, limit: int = 20) -> list[JobRecord]:
        records: list[JobRecord] = []
        if not self.jobs_dir.exists():
            return records
        for child in self.jobs_dir.iterdir():
            status_path = child / "status.json"
            if status_path.is_file():
                try:
                    records.append(
                        JobRecord.model_validate_json(status_path.read_text(encoding="utf-8"))
                    )
                except Exception as exc:
                    logger.warning("Skipping corrupt job status %s: %s", status_path, exc)
        records.sort(key=lambda r: r.created_at, reverse=True)
        return records[:limit]

    def input_pdf_exists(self, job_id: str) -> bool:
        path = self.input_pdf_path(job_id)
        return path.is_file() and path.stat().st_size > 0

    def generate_upload_url(
        self,
        *,
        job_id: str,
        content_type: str,
        api_base_url: str,
        expires_in_seconds: int = 900,
    ) -> tuple[str, dict[str, str]]:
        self._job_dir(job_id).mkdir(parents=True, exist_ok=True)
        url = f"{api_base_url.rstrip('/')}/jobs/{job_id}/upload-local"
        return url, {"Content-Type": content_type}

    def generate_download_url(
        self,
        *,
        job_id: str,
        output_filename: str,
        api_base_url: str,
        expires_in_seconds: int = 3600,
    ) -> str:
        return f"{api_base_url.rstrip('/')}/jobs/{job_id}/file"

    def write_local_upload(self, job_id: str, data: bytes) -> int:
        dest = self.input_pdf_path(job_id)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
        return len(data)

    def download_input_pdf(self, job_id: str, dest: Path) -> Path:
        src = self.input_pdf_path(job_id)
        if not src.exists():
            raise FileNotFoundError(f"Uploaded PDF not found for job {job_id}: {src}")
        dest.parent.mkdir(parents=True, exist_ok=True)
        if src.resolve() != dest.resolve():
            shutil.copy2(src, dest)
        return dest

    def upload_output_file(self, job_id: str, output_filename: str, local_path: Path) -> int:
        dest = self.output_file_path(job_id, output_filename)
        dest.parent.mkdir(parents=True, exist_ok=True)
        if local_path.resolve() != dest.resolve():
            shutil.copy2(local_path, dest)
        return dest.stat().st_size

    def sync_workspace_down(self, job_id: str, workspace_dir: Path) -> None:
        src = self._job_dir(job_id) / "workspace"
        if src.exists() and src.resolve() != workspace_dir.resolve():
            shutil.copytree(src, workspace_dir, dirs_exist_ok=True)

    def sync_workspace_up(self, job_id: str, workspace_dir: Path) -> None:
        dest = self._job_dir(job_id) / "workspace"
        if workspace_dir.exists() and workspace_dir.resolve() != dest.resolve():
            shutil.copytree(workspace_dir, dest, dirs_exist_ok=True)


class GCSStorageBackend:
    """Google Cloud Storage backend using IAM SignBlob V4 Signed URLs on Cloud Run."""

    backend_name = "gcs"

    def __init__(self, bucket_name: str, *, signing_service_account: Optional[str] = None) -> None:
        from google.cloud import storage  # type: ignore[import-not-found]

        self.bucket_name = bucket_name
        self.signing_service_account = (
            signing_service_account
            or os.environ.get("GCS_SIGNING_SERVICE_ACCOUNT", "").strip()
            or None
        )
        self._client = storage.Client()
        self._bucket = self._client.bucket(bucket_name)

    def _blob_path(self, job_id: str, *parts: str) -> str:
        safe = "".join(ch for ch in job_id if ch.isalnum() or ch in ("-", "_"))
        if not safe or safe != job_id:
            raise ValueError(f"Invalid job_id: {job_id!r}")
        return "/".join(["jobs", safe, *parts])

    def _sign_url(
        self,
        blob_name: str,
        *,
        method: str,
        expires_in_seconds: int,
        content_type: Optional[str] = None,
        response_disposition: Optional[str] = None,
    ) -> str:
        import google.auth
        from google.auth.transport import requests as auth_requests

        blob = self._bucket.blob(blob_name)
        kwargs: dict[str, object] = {
            "version": "v4",
            "expiration": timedelta(seconds=expires_in_seconds),
            "method": method,
        }
        if content_type:
            kwargs["content_type"] = content_type
        if response_disposition:
            kwargs["response_disposition"] = response_disposition

        credentials, _project = google.auth.default(
            scopes=["https://www.googleapis.com/auth/cloud-platform"]
        )
        # On Cloud Run, GCE metadata credentials lack a local private key and must use
        # IAM SignBlob via service_account_email + access_token.
        if not hasattr(credentials, "sign_bytes"):
            credentials.refresh(auth_requests.Request())
            sa_email = self.signing_service_account or getattr(
                credentials, "service_account_email", None
            )
            if not sa_email or sa_email == "default":
                raise RuntimeError(
                    "GCS signed URLs on Cloud Run require GCS_SIGNING_SERVICE_ACCOUNT "
                    "(or an explicit service account on the Cloud Run service)."
                )
            kwargs["service_account_email"] = sa_email
            kwargs["access_token"] = credentials.token

        return str(blob.generate_signed_url(**kwargs))

    def save_job(self, job: JobRecord) -> None:
        job.touch()
        blob = self._bucket.blob(self._blob_path(job.job_id, "status.json"))
        blob.upload_from_string(
            job.model_dump_json(indent=2) + "\n",
            content_type="application/json",
        )

    def load_job(self, job_id: str) -> Optional[JobRecord]:
        blob = self._bucket.blob(self._blob_path(job_id, "status.json"))
        if not blob.exists():
            return None
        return JobRecord.model_validate_json(blob.download_as_text(encoding="utf-8"))

    def list_jobs(self, limit: int = 20) -> list[JobRecord]:
        records: list[JobRecord] = []
        blobs = self._client.list_blobs(self.bucket_name, prefix="jobs/")
        status_blobs = [b for b in blobs if b.name.endswith("/status.json")]
        status_blobs.sort(key=lambda b: b.updated or "", reverse=True)
        for blob in status_blobs[:limit]:
            try:
                records.append(JobRecord.model_validate_json(blob.download_as_text(encoding="utf-8")))
            except Exception as exc:
                logger.warning("Skipping corrupt GCS status %s: %s", blob.name, exc)
        records.sort(key=lambda r: r.created_at, reverse=True)
        return records[:limit]

    def input_pdf_exists(self, job_id: str) -> bool:
        blob = self._bucket.blob(self._blob_path(job_id, "input.pdf"))
        return bool(blob.exists())

    def generate_upload_url(
        self,
        *,
        job_id: str,
        content_type: str,
        api_base_url: str,
        expires_in_seconds: int = 900,
    ) -> tuple[str, dict[str, str]]:
        url = self._sign_url(
            self._blob_path(job_id, "input.pdf"),
            method="PUT",
            expires_in_seconds=expires_in_seconds,
            content_type=content_type,
        )
        return url, {"Content-Type": content_type}

    def generate_download_url(
        self,
        *,
        job_id: str,
        output_filename: str,
        api_base_url: str,
        expires_in_seconds: int = 3600,
    ) -> str:
        safe_name = Path(output_filename).name
        return self._sign_url(
            self._blob_path(job_id, "output", safe_name),
            method="GET",
            expires_in_seconds=expires_in_seconds,
            response_disposition=f'attachment; filename="{safe_name}"',
        )

    def download_input_pdf(self, job_id: str, dest: Path) -> Path:
        blob = self._bucket.blob(self._blob_path(job_id, "input.pdf"))
        dest.parent.mkdir(parents=True, exist_ok=True)
        blob.download_to_filename(str(dest))
        return dest

    def upload_output_file(self, job_id: str, output_filename: str, local_path: Path) -> int:
        safe_name = Path(output_filename).name
        blob = self._bucket.blob(self._blob_path(job_id, "output", safe_name))
        content_type = "audio/mp4" if safe_name.endswith(".m4b") else "audio/wav"
        blob.upload_from_filename(str(local_path), content_type=content_type)
        return local_path.stat().st_size

    def sync_workspace_down(self, job_id: str, workspace_dir: Path) -> None:
        prefix = self._blob_path(job_id, "workspace") + "/"
        for blob in self._client.list_blobs(self.bucket_name, prefix=prefix):
            rel = blob.name[len(prefix) :]
            if not rel or rel.endswith("/"):
                continue
            target = workspace_dir / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            blob.download_to_filename(str(target))

    def sync_workspace_up(self, job_id: str, workspace_dir: Path) -> None:
        if not workspace_dir.exists():
            return
        prefix = self._blob_path(job_id, "workspace")
        # Sync key resumable checkpoints (01_parsed.md, 02_chunks.json, 03_script.json, and WAVs)
        for file_path in workspace_dir.rglob("*"):
            if not file_path.is_file():
                continue
            rel = file_path.relative_to(workspace_dir).as_posix()
            if rel.startswith(".") or rel.endswith(".tmp") or rel.endswith(".m4b"):
                continue
            blob = self._bucket.blob(f"{prefix}/{rel}")
            blob.upload_from_filename(str(file_path))
