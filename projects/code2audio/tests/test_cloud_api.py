"""Tests for the Code2Audio Cloud Run control plane API, auth gate, and dispatcher."""

from __future__ import annotations

import json
from pathlib import Path

import httpx
from fastapi.testclient import TestClient

from code2audio.cloud.api import create_app
from code2audio.cloud.auth import SlidingWindowRateLimiter, StudioAuthManager
from code2audio.cloud.dispatcher import CloudRunJobsDispatcher, LocalSimulatedDispatcher
from code2audio.cloud.models import JobRecord
from code2audio.cloud.storage import LocalStorageBackend


def _build_test_client(tmp_path: Path, *, max_attempts: int = 8) -> TestClient:
    storage = LocalStorageBackend(tmp_path / "data")
    dispatcher = LocalSimulatedDispatcher(storage, step_delay_seconds=0.0, run_async=False)
    auth = StudioAuthManager(
        passphrase="super-secret-studio-pass",
        ttl_seconds=3600,
        rate_limiter=SlidingWindowRateLimiter(max_attempts=max_attempts, window_seconds=900),
    )
    app = create_app(storage=storage, dispatcher=dispatcher, auth_manager=auth, max_active_jobs=2)
    return TestClient(app)


def test_health_and_public_sample_endpoints(tmp_path: Path) -> None:
    client = _build_test_client(tmp_path)

    health = client.get("/health")
    assert health.status_code == 200
    body = health.json()
    assert body["status"] == "ok"
    assert body["service"] == "code2audio-api"
    assert body["studio_auth_configured"] is True

    sample = client.get("/sample")
    assert sample.status_code == 200
    sample_data = sample.json()
    assert len(sample_data["chunks"]) >= 5
    assert sample_data["gemini_model"] == "gemini-2.5-flash"
    assert sample_data["audio_url"].endswith("/sample/audio")

    audio = client.get("/sample/audio")
    assert audio.status_code == 200
    assert audio.headers["content-type"].startswith("audio/wav")
    assert audio.content[:4] == b"RIFF"


def test_unauthenticated_users_cannot_upload_or_enqueue(tmp_path: Path) -> None:
    client = _build_test_client(tmp_path)

    res_up = client.post(
        "/jobs/upload-url",
        json={"filename": "book.pdf", "file_size_bytes": 1024},
    )
    assert res_up.status_code == 401

    res_job = client.post(
        "/jobs",
        json={"job_id": "c2a_1234567890ab", "filename": "book.pdf"},
    )
    assert res_job.status_code == 401

    # Public queue overview remains readable without a password
    res_list = client.get("/jobs")
    assert res_list.status_code == 200
    assert res_list.json()["authenticated"] is False


def test_passphrase_rate_limiting_and_unlock_flow(tmp_path: Path) -> None:
    client = _build_test_client(tmp_path, max_attempts=3)

    for _ in range(3):
        bad = client.post("/auth/unlock", json={"passphrase": "wrong"})
        assert bad.status_code == 401

    # 4th attempt should be rate limited
    limited = client.post("/auth/unlock", json={"passphrase": "super-secret-studio-pass"})
    assert limited.status_code == 429


def test_authenticated_end_to_end_upload_enqueue_and_download(tmp_path: Path) -> None:
    client = _build_test_client(tmp_path)

    unlock = client.post("/auth/unlock", json={"passphrase": "super-secret-studio-pass"})
    assert unlock.status_code == 200
    token = unlock.json()["token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Verify auth status
    status_res = client.get("/auth/status", headers=headers)
    assert status_res.status_code == 200
    assert status_res.json()["authenticated"] is True

    # 1. Request upload URL
    up_res = client.post(
        "/jobs/upload-url",
        headers=headers,
        json={"filename": "Designing Data-Intensive Apps.pdf", "file_size_bytes": 4096},
    )
    assert up_res.status_code == 200
    up_data = up_res.json()
    job_id = up_data["job_id"]
    assert up_data["upload_url"].endswith(f"/jobs/{job_id}/upload-local")

    # 2. Upload PDF bytes to local upload endpoint
    put_res = client.put(
        f"/jobs/{job_id}/upload-local",
        headers={**headers, "Content-Type": "application/pdf"},
        content=b"%PDF-1.4 simulated book content",
    )
    assert put_res.status_code == 200

    # 3. Enqueue job (runs synchronously in test simulator)
    enq_res = client.post(
        "/jobs",
        headers=headers,
        json={
            "job_id": job_id,
            "filename": "Designing Data-Intensive Apps.pdf",
            "file_size_bytes": 4096,
            "options": {
                "mode": "preview",
                "gemini_model": "gemini-2.5-flash",
                "voice": "af_heart",
                "code_voice": "am_adam",
                "signpost_mode": "both",
            },
        },
    )
    assert enq_res.status_code == 202
    job_data = enq_res.json()
    assert job_data["state"] == "completed"
    assert job_data["progress_percent"] == 100
    assert job_data["output_filename"] is not None

    # 4. Unauthenticated GET /jobs sanitizes private filename
    public_list = client.get("/jobs")
    assert public_list.status_code == 200
    pub_job = public_list.json()["jobs"][0]
    assert "filename" not in pub_job
    assert pub_job["book_label"].startswith("PDF Job #")

    # 5. Authenticated download URL + file retrieval
    dl_meta = client.get(f"/jobs/{job_id}/download", headers=headers)
    assert dl_meta.status_code == 200
    dl_url = dl_meta.json()["download_url"]
    assert "/file?token=" in dl_url

    # Unauthenticated download must be rejected
    assert client.get(f"/jobs/{job_id}/download").status_code == 401

    # Fetch file bytes using token query param
    file_path = dl_url.split("/jobs/", 1)[1]
    file_res = client.get(f"/jobs/{file_path}")
    assert file_res.status_code == 200
    assert file_res.content[:4] == b"RIFF"


def test_cloud_run_jobs_dispatcher_sends_v2_run_request() -> None:
    captured: list[dict[str, object]] = []

    def _handler(request: httpx.Request) -> httpx.Response:
        captured.append(
            {
                "url": str(request.url),
                "auth": request.headers.get("authorization"),
                "body": json.loads(request.content.decode("utf-8")),
            }
        )
        return httpx.Response(
            200,
            json={
                "name": "projects/my-proj/locations/us-central1/operations/op-1",
                "metadata": {
                    "name": "projects/my-proj/locations/us-central1/jobs/code2audio-worker/executions/exec-99"
                },
            },
        )

    with httpx.Client(transport=httpx.MockTransport(_handler)) as http_client:
        dispatcher = CloudRunJobsDispatcher(
            project_id="my-proj",
            region="us-central1",
            job_name="code2audio-worker",
            http_client=http_client,
        )
        dispatcher._get_bearer_token = lambda: "fake-gcp-token"  # type: ignore[method-assign]

        job = JobRecord(job_id="c2a_abcdef123456", filename="rust.pdf", book_slug="rust")
        res = dispatcher.dispatch(job)

    assert res.accelerator == "nvidia-l4"
    assert res.execution_name.endswith("executions/exec-99")
    assert len(captured) == 1
    assert (
        captured[0]["url"]
        == "https://run.googleapis.com/v2/projects/my-proj/locations/us-central1/jobs/code2audio-worker:run"
    )
    assert captured[0]["auth"] == "Bearer fake-gcp-token"
    env_vars = captured[0]["body"]["overrides"]["containerOverrides"][0]["env"]  # type: ignore[index]
    assert env_vars == [{"name": "CODE2AUDIO_JOB_ID", "value": "c2a_abcdef123456"}]


def test_security_hardening_guards(tmp_path: Path) -> None:
    from code2audio.config import ChunkerConfig
    from code2audio.stages.chunker import chunk_markdown

    # 1. Path traversal / absolute paths in Markdown image syntax must NOT become figure chunks
    md = "# Chapter 1\n\n![secret](/etc/passwd)\n\n![leak](../../.env)\n"
    manifest = chunk_markdown(md, book_slug="sec_test", config=ChunkerConfig())
    assert all(c.kind != "figure" for c in manifest.chunks)

    # 2. Spoofing leftmost X-Forwarded-For cannot bypass rate limiting
    client = _build_test_client(tmp_path, max_attempts=2)
    for i in range(2):
        res = client.post(
            "/auth/unlock",
            headers={"X-Forwarded-For": f"10.0.0.{i}, 203.0.113.9"},
            json={"passphrase": "wrong"},
        )
        assert res.status_code == 401
    blocked = client.post(
        "/auth/unlock",
        headers={"X-Forwarded-For": "10.0.0.99, 203.0.113.9"},
        json={"passphrase": "super-secret-studio-pass"},
    )
    assert blocked.status_code == 429

    # 3. Invalid job_id returns 400 (not 500)
    bad_id = client.get("/jobs/bad!id")
    assert bad_id.status_code == 400

    # 4. Non-PDF upload rejected & failed job details sanitized on public endpoint
    client2 = _build_test_client(tmp_path / "c2")
    tok = client2.post("/auth/unlock", json={"passphrase": "super-secret-studio-pass"}).json()["token"]
    hdr = {"Authorization": f"Bearer {tok}"}
    job_id = client2.post(
        "/jobs/upload-url",
        headers=hdr,
        json={"filename": "fake.pdf", "file_size_bytes": 100},
    ).json()["job_id"]
    bad_put = client2.put(
        f"/jobs/{job_id}/upload-local",
        headers={**hdr, "Content-Type": "application/pdf"},
        content=b"NOT_A_PDF_HEADER",
    )
    assert bad_put.status_code == 400


def test_disabled_gpu_dispatcher_keeps_demo_live_and_blocks_gpu_jobs(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setenv("CODE2AUDIO_DISPATCHER", "disabled")
    storage = LocalStorageBackend(tmp_path / "data")
    auth = StudioAuthManager(passphrase="super-secret-studio-pass", ttl_seconds=3600)
    app = create_app(storage=storage, auth_manager=auth, max_active_jobs=2)
    client = TestClient(app)

    health = client.get("/health")
    assert health.status_code == 200
    body = health.json()
    assert body["status"] == "ok"
    assert body["dispatcher"] == "gpu-disabled"
    assert body["gpu_job_configured"] is False
    assert body["storage_ready"] is True

    assert client.get("/sample").status_code == 200
    assert client.get("/sample/audio").status_code == 200

    jobs_res = client.get("/jobs")
    assert jobs_res.status_code == 200
    assert jobs_res.json()["jobs"] == []

    tok = client.post("/auth/unlock", json={"passphrase": "super-secret-studio-pass"}).json()["token"]
    hdr = {"Authorization": f"Bearer {tok}"}

    up_res = client.post(
        "/jobs/upload-url",
        headers=hdr,
        json={"filename": "book.pdf", "file_size_bytes": 1024},
    )
    assert up_res.status_code == 503

    enq_res = client.post(
        "/jobs",
        headers=hdr,
        json={"job_id": "c2a_1234567890ab", "filename": "book.pdf"},
    )
    assert enq_res.status_code == 503


def test_storage_failure_resilience_in_health_and_jobs(tmp_path: Path) -> None:
    class _BrokenListStorage(LocalStorageBackend):
        def list_jobs(self, limit: int = 20) -> list[JobRecord]:
            raise RuntimeError("bucket not found")

    storage = _BrokenListStorage(tmp_path / "data")
    dispatcher = LocalSimulatedDispatcher(storage, step_delay_seconds=0.0, run_async=False)
    auth = StudioAuthManager(passphrase="super-secret-studio-pass", ttl_seconds=3600)
    app = create_app(storage=storage, dispatcher=dispatcher, auth_manager=auth, max_active_jobs=2)
    client = TestClient(app)

    health = client.get("/health")
    assert health.status_code == 200
    body = health.json()
    assert body["status"] == "ok"
    assert body["storage_ready"] is False
    assert body["active_jobs"] == 0

    jobs_res = client.get("/jobs")
    assert jobs_res.status_code == 200
    assert jobs_res.json()["jobs"] == []
    assert jobs_res.json()["active_jobs"] == 0
