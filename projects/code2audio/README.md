# Code2Audio — Cloud Run L4 GPU Audiobook Pipeline

A staged, resumable PDF-to-audiobook pipeline that converts technical software engineering PDFs into chaptered `.m4b` audiobooks. Instead of reading raw syntax aloud, Code2Audio parses layout-aware Markdown with **Docling**, routes code blocks, Markdown tables, and extracted diagrams through the **Gemini API** (`gemini-2.5-flash` / `gemini-2.5-pro`), synthesizes dual-voice neural speech + chimes with **Kokoro-82M** on a scale-to-zero **Cloud Run NVIDIA L4 GPU Job**, and packages chaptered `.m4b` audio with **FFmpeg**.

---

## Architecture: Control Plane vs. GPU Data Plane

Separating the **CPU-only Control Plane** from the **GPU Worker Job** ensures that portfolio visitors and `/health` mesh telemetry never wake up an NVIDIA L4 GPU:

1. **`code2audio-api` (Cloud Run Service — CPU, 512 MiB, scales to zero)**
   - Public routes: `GET /health`, `GET /sample`, `GET /sample/audio`, sanitized read-only `GET /jobs`.
   - Owner-gated routes (passphrase -> HMAC-SHA256 bearer token + per-IP rate limiting):
     - `POST /jobs/upload-url` -> mints a short-lived **GCS V4 Signed PUT URL** so PDFs up to 250 MB upload directly from the browser to Cloud Storage (bypassing Cloud Run's 32 MB request limit).
     - `POST /jobs` -> validates upload, enforces concurrent GPU job cap, and calls the **Cloud Run Jobs Admin API v2** (`jobs/code2audio-worker:run`) with `CODE2AUDIO_JOB_ID`.
     - `GET /jobs/{id}/download` -> returns a time-limited **GCS V4 Signed GET URL** for the finished `.m4b`.
2. **`code2audio-worker` (Cloud Run Job — 1x NVIDIA L4 24 GB VRAM, 4 vCPU, 16 GiB RAM)**
   - Boots in seconds, downloads `input.pdf` and any prior stage checkpoints from GCS, runs all 5 stages (`parse` -> `chunk` -> `narrate` -> `synth` -> `build`), syncs checkpoints back to GCS (plus a `SIGTERM` handler for GPU preemption resilience), uploads `<book_slug>.m4b`, and exits to `$0`.

---

## One-Time GCP Setup (Using Your Google AI Ultra Monthly Cloud Credits)

Run these commands once against your portfolio GCP project (the same `PROJECT_ID` used by `.github/workflows/deploy.yml`):

```bash
export PROJECT_ID="your-gcp-project-id"
export REGION="us-central1"
export BUCKET="${PROJECT_ID}-code2audio-jobs"

# 1. Enable required APIs
gcloud services enable \
  run.googleapis.com \
  storage.googleapis.com \
  secretmanager.googleapis.com \
  iamcredentials.googleapis.com \
  --project="$PROJECT_ID"

# 2. Create the job artifacts GCS bucket & apply CORS for browser direct uploads
gcloud storage buckets create "gs://${BUCKET}" \
  --location="$REGION" \
  --uniform-bucket-level-access \
  --project="$PROJECT_ID"

gcloud storage buckets update "gs://${BUCKET}" \
  --cors-file=projects/code2audio/gcs-cors.json \
  --project="$PROJECT_ID"

# Optional: auto-delete raw PDFs & audiobooks after 30 days to keep storage near $0
# (Add a lifecycle rule in Cloud Storage console if desired)

# 3. Create dedicated runtime service accounts (API control plane + GPU worker)
gcloud iam service-accounts create code2audio-api-sa \
  --display-name="Code2Audio Control Plane API" \
  --project="$PROJECT_ID"

gcloud iam service-accounts create code2audio-worker-sa \
  --display-name="Code2Audio L4 GPU Job Worker" \
  --project="$PROJECT_ID"

# Grant API SA: GCS bucket access, IAM SignBlob (for V4 Signed URLs), and Cloud Run Job execution
gcloud storage buckets add-iam-policy-binding "gs://${BUCKET}" \
  --member="serviceAccount:code2audio-api-sa@${PROJECT_ID}.iam.gserviceaccount.com" \
  --role="roles/storage.objectAdmin"

gcloud iam service-accounts add-iam-policy-binding \
  "code2audio-api-sa@${PROJECT_ID}.iam.gserviceaccount.com" \
  --member="serviceAccount:code2audio-api-sa@${PROJECT_ID}.iam.gserviceaccount.com" \
  --role="roles/iam.serviceAccountTokenCreator" \
  --project="$PROJECT_ID"

# Scope Cloud Run Job execution strictly to the code2audio-worker job (least privilege)
gcloud run jobs add-iam-policy-binding code2audio-worker \
  --region="$REGION" \
  --member="serviceAccount:code2audio-api-sa@${PROJECT_ID}.iam.gserviceaccount.com" \
  --role="roles/run.jobsExecutorWithOverrides" \
  --project="$PROJECT_ID"

# Grant Worker SA: GCS bucket access
gcloud storage buckets add-iam-policy-binding "gs://${BUCKET}" \
  --member="serviceAccount:code2audio-worker-sa@${PROJECT_ID}.iam.gserviceaccount.com" \
  --role="roles/storage.objectAdmin"

# 4. Store your Studio Passphrase & Gemini API Key in Secret Manager
printf '%s' 'YOUR_STRONG_STUDIO_PASSPHRASE' | gcloud secrets create code2audio-studio-passphrase \
  --data-file=- --project="$PROJECT_ID"

printf '%s' 'YOUR_GEMINI_API_KEY' | gcloud secrets create code2audio-gemini-api-key \
  --data-file=- --project="$PROJECT_ID"

gcloud secrets add-iam-policy-binding code2audio-studio-passphrase \
  --member="serviceAccount:code2audio-api-sa@${PROJECT_ID}.iam.gserviceaccount.com" \
  --role="roles/secretmanager.secretAccessor" \
  --project="$PROJECT_ID"

gcloud secrets add-iam-policy-binding code2audio-gemini-api-key \
  --member="serviceAccount:code2audio-worker-sa@${PROJECT_ID}.iam.gserviceaccount.com" \
  --role="roles/secretmanager.secretAccessor" \
  --project="$PROJECT_ID"

# 5. Grant your GitHub Actions deployer SA permission to act as both runtime SAs
gcloud iam service-accounts add-iam-policy-binding \
  "code2audio-api-sa@${PROJECT_ID}.iam.gserviceaccount.com" \
  --member="serviceAccount:github-deployer@${PROJECT_ID}.iam.gserviceaccount.com" \
  --role="roles/iam.serviceAccountUser" \
  --project="$PROJECT_ID"

gcloud iam service-accounts add-iam-policy-binding \
  "code2audio-worker-sa@${PROJECT_ID}.iam.gserviceaccount.com" \
  --member="serviceAccount:github-deployer@${PROJECT_ID}.iam.gserviceaccount.com" \
  --role="roles/iam.serviceAccountUser" \
  --project="$PROJECT_ID"
```

Then set one optional GitHub Repository Variable (`CODE2AUDIO_BUCKET=${PROJECT_ID}-code2audio-jobs` — or leave it unset to default to `${PROJECT_ID}-code2audio-jobs`), and push to `main`!

> **CI/CD GPU safety note:** Pushes to `main` and `workflow_dispatch` with `service: all` deploy **only** the CPU-only `code2audio-api` service — no NVIDIA L4 GPU worker is built or provisioned automatically. When the optional bucket, `code2audio-api-sa`, and `code2audio-worker` job are not present, the API runs safely in CPU-only demo mode (`CODE2AUDIO_DISPATCHER=disabled`). To build and deploy the optional GPU worker later, run the workflow manually via `workflow_dispatch` with `service: code2audio-gpu-worker`.

---

## Local Development & Tests

Run the full test suite locally (no GPU or GCP credentials needed):

```bash
cd projects/code2audio
uv run --extra dev pytest -v
```

Run the local control plane API standalone (uses local storage + built-in 5-stage simulator):

```bash
STUDIO_PASSPHRASE=local-dev-pass uv run --extra api uvicorn code2audio.cloud.api:app --reload --port 8085
```
