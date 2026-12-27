"""Job dispatchers: Cloud Run GPU Jobs API v2 and Local dev/test simulator."""

from __future__ import annotations

import logging
import os
import shutil
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Protocol

import httpx

from code2audio.cloud.models import ChapterMarker, JobRecord, utc_now_iso
from code2audio.cloud.sample import get_sample_audio_path
from code2audio.cloud.storage import LocalStorageBackend, StorageBackend

logger = logging.getLogger(__name__)


@dataclass
class DispatchResult:
    execution_name: str
    accelerator: str


class JobDispatcher(Protocol):
    dispatcher_name: str
    is_gpu_configured: bool

    def dispatch(self, job: JobRecord) -> DispatchResult: ...


class CloudRunJobsDispatcher:
    """Triggers a GPU-enabled Google Cloud Run Job execution via Cloud Run Admin API v2."""

    dispatcher_name = "cloud-run-gpu-jobs"

    def __init__(
        self,
        *,
        project_id: Optional[str] = None,
        region: Optional[str] = None,
        job_name: Optional[str] = None,
        gpu_accelerator: str = "nvidia-l4",
        http_client: Optional[httpx.Client] = None,
    ) -> None:
        self.project_id = (
            project_id
            or os.environ.get("GCP_PROJECT_ID")
            or os.environ.get("GOOGLE_CLOUD_PROJECT")
            or ""
        ).strip()
        self.region = (region or os.environ.get("GCP_REGION") or "us-central1").strip()
        self.job_name = (
            job_name or os.environ.get("CLOUD_RUN_WORKER_JOB") or "code2audio-worker"
        ).strip()
        self.gpu_accelerator = gpu_accelerator
        self._http_client = http_client

    @property
    def is_gpu_configured(self) -> bool:
        return bool(self.project_id and self.region and self.job_name)

    def _get_bearer_token(self) -> str:
        import google.auth
        from google.auth.transport import requests as auth_requests

        credentials, detected_project = google.auth.default(
            scopes=["https://www.googleapis.com/auth/cloud-platform"]
        )
        if not self.project_id and detected_project:
            self.project_id = detected_project
        credentials.refresh(auth_requests.Request())
        if not credentials.token:
            raise RuntimeError("Unable to obtain GCP access token for Cloud Run Jobs API.")
        return str(credentials.token)

    def dispatch(self, job: JobRecord) -> DispatchResult:
        token = self._get_bearer_token()
        if not self.project_id:
            raise RuntimeError(
                "GCP_PROJECT_ID is not configured; cannot trigger Cloud Run GPU Job."
            )

        url = (
            f"https://run.googleapis.com/v2/projects/{self.project_id}"
            f"/locations/{self.region}/jobs/{self.job_name}:run"
        )
        payload = {
            "overrides": {
                "containerOverrides": [
                    {
                        "env": [
                            {"name": "CODE2AUDIO_JOB_ID", "value": job.job_id},
                        ]
                    }
                ]
            }
        }
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        }

        own_client = self._http_client is None
        client = self._http_client or httpx.Client(timeout=30.0)
        try:
            response = client.post(url, headers=headers, json=payload)
            if response.status_code >= 400:
                raise RuntimeError(
                    f"Cloud Run Jobs API returned HTTP {response.status_code}: "
                    f"{response.text[:500]}"
                )
            data = response.json()
            # LRO response embeds metadata.name or name for the execution
            execution_name = (
                data.get("metadata", {}).get("name")
                or data.get("response", {}).get("name")
                or data.get("name")
                or f"{self.job_name}/{job.job_id}"
            )
            return DispatchResult(
                execution_name=str(execution_name),
                accelerator=self.gpu_accelerator,
            )
        finally:
            if own_client:
                client.close()


class DisabledGPUDispatcher:
    """Safe no-op dispatcher used when the optional GPU worker is not deployed."""

    dispatcher_name = "gpu-disabled"
    is_gpu_configured = False

    def dispatch(self, job: JobRecord) -> DispatchResult:
        raise RuntimeError(
            "GPU worker is disabled on this deployment. Deploy the optional "
            "code2audio-gpu-worker Cloud Run Job to enable live PDF conversion."
        )


class LocalSimulatedDispatcher:
    """Local dev & test dispatcher that walks a job through all 5 stages without a GPU."""

    dispatcher_name = "local-simulator"
    is_gpu_configured = False

    def __init__(
        self,
        storage: StorageBackend,
        *,
        step_delay_seconds: float = 0.7,
        run_async: bool = True,
    ) -> None:
        self.storage = storage
        self.step_delay_seconds = step_delay_seconds
        self.run_async = run_async

    def dispatch(self, job: JobRecord) -> DispatchResult:
        execution_name = f"local-sim-{job.job_id}"
        if self.run_async:
            thread = threading.Thread(
                target=self._run_simulation,
                args=(job.job_id,),
                daemon=True,
                name=f"code2audio-sim-{job.job_id}",
            )
            thread.start()
        else:
            self._run_simulation(job.job_id)
        return DispatchResult(execution_name=execution_name, accelerator="local-cpu-sim")

    def _run_simulation(self, job_id: str) -> None:
        steps = [
            ("parsing", "parse", 18, 1, 1, "Docling layout-aware PDF extraction (simulated)"),
            ("chunking", "chunk", 34, 5, 5, "Markdown AST chunking + symbol normalization"),
            ("narrating", "narrate", 58, 2, 2, "Gemini 2.5 Flash code & table narration"),
            ("synthesizing", "synth", 84, 5, 5, "Kokoro-82M dual-voice TTS + chime signposts"),
            ("packaging", "build", 96, 1, 1, "FFmpeg AAC encoding + FFMETADATA1 chapters"),
        ]
        try:
            for state, stage_key, pct, done, total, detail in steps:
                if self.step_delay_seconds > 0:
                    time.sleep(self.step_delay_seconds)
                rec = self.storage.load_job(job_id)
                if rec is None:
                    return
                rec.state = state  # type: ignore[assignment]
                rec.progress_percent = pct
                rec.current_detail = detail
                snap = rec.stages[stage_key]
                snap.status = "running"
                snap.started_at = snap.started_at or utc_now_iso()
                snap.completed_items = done
                snap.total_items = total
                snap.detail = detail
                self.storage.save_job(rec)

                if self.step_delay_seconds > 0:
                    time.sleep(self.step_delay_seconds * 0.4)

                snap.status = "completed"
                snap.completed_at = utc_now_iso()
                self.storage.save_job(rec)

            rec = self.storage.load_job(job_id)
            if rec is None:
                return

            # Package a real playable sample WAV as the simulated output artifact
            sample_wav = get_sample_audio_path()
            out_name = f"{rec.book_slug}_preview.wav" if rec.options.mode == "preview" else f"{rec.book_slug}.wav"
            if sample_wav.exists():
                size = self.storage.upload_output_file(job_id, out_name, sample_wav)
            else:
                if isinstance(self.storage, LocalStorageBackend):
                    tmp = self.storage.output_file_path(job_id, out_name)
                    tmp.parent.mkdir(parents=True, exist_ok=True)
                    tmp.write_bytes(b"RIFF\x24\x00\x00\x00WAVEfmt ")
                    size = tmp.stat().st_size
                else:
                    size = 0

            rec.state = "completed"
            rec.progress_percent = 100
            rec.current_detail = "Audiobook ready for download (local dev simulator)"
            rec.chunk_counts = {"heading": 1, "prose": 2, "code": 1, "table": 1}
            rec.chapters = [
                ChapterMarker(
                    chapter_index=0,
                    title=rec.options.title or "Chapter 1: Simulated Preview",
                    start_ms=0,
                    end_ms=70716,
                )
            ]
            rec.total_duration_ms = 70716
            rec.output_filename = out_name
            rec.output_size_bytes = size
            rec.completed_at = utc_now_iso()
            self.storage.save_job(rec)
        except Exception as exc:
            logger.exception("Simulated job %s failed", job_id)
            rec = self.storage.load_job(job_id)
            if rec is not None:
                rec.state = "failed"
                rec.error = str(exc)
                rec.current_detail = f"Failed: {exc}"
                self.storage.save_job(rec)
