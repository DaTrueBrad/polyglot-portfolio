"""Cloud Run L4 GPU Job worker entrypoint for Code2Audio.

Invoked by Cloud Run Jobs with `CODE2AUDIO_JOB_ID` in the environment.
Downloads the uploaded PDF + any prior checkpoints from GCS, runs the 5-stage
Code2Audio pipeline (Docling -> Chunker -> Gemini API -> Kokoro-82M on CUDA L4 -> FFmpeg),
persists live progress to status.json, and uploads the final chaptered .m4b audiobook.
"""

from __future__ import annotations

import logging
import os
import signal
import sys
import tempfile
import time
from pathlib import Path
from typing import Optional

from code2audio.cloud.models import ChapterMarker, JobRecord, utc_now_iso
from code2audio.cloud.storage import GCSStorageBackend, LocalStorageBackend, StorageBackend
from code2audio.config import load_config
from code2audio.models import BookManifest
from code2audio.stages.chunker import run_chunker
from code2audio.stages.narrator import run_narrator
from code2audio.stages.packager import package_m4b
from code2audio.stages.parser import parse_pdf
from code2audio.stages.synthesizer import run_synthesizer
from code2audio.utils.workspace import WorkspacePaths, save_manifest

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("code2audio.worker")


MAX_FULL_CHUNKS = int(os.environ.get("CODE2AUDIO_MAX_CHUNKS", "1500"))
MAX_FULL_LLM_CHUNKS = int(os.environ.get("CODE2AUDIO_MAX_LLM_CHUNKS", "250"))


def _build_storage() -> StorageBackend:
    bucket = os.environ.get("CODE2AUDIO_BUCKET", "").strip()
    if bucket:
        return GCSStorageBackend(bucket)
    data_dir = Path(os.environ.get("CODE2AUDIO_DATA_DIR", "/tmp/code2audio-data"))
    return LocalStorageBackend(data_dir)


def _trim_manifest_for_preview(
    manifest: BookManifest,
    *,
    max_chapters: int,
    max_code: int,
) -> BookManifest:
    allowed_chapters = set(manifest.chapter_indices()[:max_chapters])
    selected = []
    llm_count = 0
    for chunk in manifest.chunks:
        if chunk.chapter_index not in allowed_chapters:
            continue
        if chunk.is_llm_narrated:
            if llm_count >= max_code:
                continue
            llm_count += 1
        selected.append(chunk.model_copy(deep=True))
    return BookManifest(
        book_slug=manifest.book_slug,
        title=f"{manifest.title} (Preview)",
        author=manifest.author,
        source_pdf=manifest.source_pdf,
        chunks=selected,
    )


def execute_job(job_id: str, storage: StorageBackend) -> JobRecord:
    """Run all 5 pipeline stages for `job_id`, syncing checkpoints & status to storage."""
    job = storage.load_job(job_id)
    if job is None:
        raise RuntimeError(f"Job record not found for job_id={job_id!r}")

    cfg = load_config()
    opts = job.options
    cfg.parser.extract_figures = opts.extract_figures
    cfg.parser.do_ocr = opts.do_ocr
    cfg.narrator.model = opts.gemini_model
    cfg.synthesizer.voice = opts.voice
    cfg.synthesizer.code_voice = opts.code_voice
    cfg.synthesizer.signpost_mode = opts.signpost_mode
    cfg.packager.bitrate = opts.bitrate

    # Throttle status.json writes during fine-grained chunk loops
    last_flush = [0.0]

    def _save_job(force: bool = False) -> None:
        now = time.monotonic()
        if force or (now - last_flush[0]) >= 2.5:
            storage.save_job(job)
            last_flush[0] = now

    with tempfile.TemporaryDirectory(prefix=f"code2audio_{job_id}_") as tmp:
        tmp_root = Path(tmp)
        pdf_path = tmp_root / "input.pdf"
        ws = WorkspacePaths(root=tmp_root / "workspace" / job.book_slug)
        ws.ensure_dirs()

        # Best-effort SIGTERM checkpoint flush for Cloud Run GPU preemption resilience
        def _handle_sigterm(signum: int, _frame: object) -> None:
            logger.warning("Received signal %s; flushing checkpoints to storage...", signum)
            try:
                storage.sync_workspace_up(job_id, ws.root)
                job.current_detail = "Interrupted by Cloud Run (checkpoint saved for retry)"
                storage.save_job(job)
            finally:
                sys.exit(143)

        signal.signal(signal.SIGTERM, _handle_sigterm)

        try:
            # Restore any prior checkpoints from earlier attempts
            storage.sync_workspace_down(job_id, ws.root)
            storage.download_input_pdf(job_id, pdf_path)

            # Stage 1: Parse PDF with Docling
            job.state = "parsing"
            job.progress_percent = 8
            job.current_detail = f"Stage 1/5: Parsing {job.filename} with Docling..."
            job.stages["parse"].status = "running"
            job.stages["parse"].started_at = utc_now_iso()
            job.stages["parse"].detail = "Running Docling layout-aware PDF extraction"
            _save_job(force=True)

            parse_pdf(pdf_path, ws, cfg.parser)
            storage.sync_workspace_up(job_id, ws.root)

            job.stages["parse"].status = "completed"
            job.stages["parse"].completed_items = 1
            job.stages["parse"].total_items = 1
            job.stages["parse"].completed_at = utc_now_iso()
            job.stages["parse"].detail = f"Parsed {ws.parsed_md.stat().st_size:,} bytes of Markdown"
            job.progress_percent = 20
            _save_job(force=True)

            # Stage 2: Chunk Markdown AST
            job.state = "chunking"
            job.current_detail = "Stage 2/5: Chunking Markdown AST & attaching context windows..."
            job.stages["chunk"].status = "running"
            job.stages["chunk"].started_at = utc_now_iso()
            _save_job(force=True)

            manifest = run_chunker(
                ws,
                cfg.chunker,
                title=opts.title,
                author=opts.author or cfg.packager.author,
                source_pdf=job.filename,
            )
            if opts.mode == "preview":
                manifest = _trim_manifest_for_preview(
                    manifest,
                    max_chapters=opts.preview_chapters,
                    max_code=opts.preview_max_code,
                )
                save_manifest(manifest, ws.chunks_json)
            else:
                llm_chunks = sum(1 for c in manifest.chunks if c.is_llm_narrated)
                if len(manifest.chunks) > MAX_FULL_CHUNKS or llm_chunks > MAX_FULL_LLM_CHUNKS:
                    raise ValueError(
                        f"Book exceeds safety limits ({len(manifest.chunks)} chunks / "
                        f"{llm_chunks} LLM blocks; max {MAX_FULL_CHUNKS} / {MAX_FULL_LLM_CHUNKS})."
                    )

            job.chunk_counts = manifest.counts_by_kind()
            total_chunks = len(manifest.chunks)
            job.stages["chunk"].status = "completed"
            job.stages["chunk"].completed_items = total_chunks
            job.stages["chunk"].total_items = total_chunks
            job.stages["chunk"].completed_at = utc_now_iso()
            job.stages["chunk"].detail = f"{total_chunks} chunks across {len(manifest.chapter_indices())} chapter(s)"
            job.progress_percent = 30
            storage.sync_workspace_up(job_id, ws.root)
            _save_job(force=True)

            # Stage 3: Narrate code/tables/figures via Gemini API
            job.state = "narrating"
            job.current_detail = f"Stage 3/5: Narrating technical blocks with {cfg.narrator.model}..."
            job.stages["narrate"].status = "running"
            job.stages["narrate"].started_at = utc_now_iso()
            job.stages["narrate"].total_items = total_chunks
            _save_job(force=True)

            def _on_narrate(done: int, total: int, label: str) -> None:
                job.stages["narrate"].completed_items = done
                job.stages["narrate"].total_items = total
                job.stages["narrate"].detail = label
                pct = 30 + int((done / max(total, 1)) * 28)
                job.progress_percent = min(58, pct)
                job.current_detail = f"Stage 3/5 ({cfg.narrator.model}): {done}/{total} chunks"
                _save_job()

            _, n_stats = run_narrator(ws, cfg.narrator, on_progress=_on_narrate)
            storage.sync_workspace_up(job_id, ws.root)

            job.stages["narrate"].status = "completed"
            job.stages["narrate"].completed_items = total_chunks
            job.stages["narrate"].completed_at = utc_now_iso()
            job.stages["narrate"].detail = (
                f"{n_stats.llm_generated} Gemini narrations, {n_stats.llm_cached} cached"
            )
            job.progress_percent = 58
            _save_job(force=True)

            # Stage 4: Synthesize speech with Kokoro-82M on L4 GPU
            job.state = "synthesizing"
            job.current_detail = "Stage 4/5: Synthesizing dual-voice speech on NVIDIA L4 GPU..."
            job.stages["synth"].status = "running"
            job.stages["synth"].started_at = utc_now_iso()
            job.stages["synth"].total_items = total_chunks
            _save_job(force=True)

            def _on_synth(done: int, total: int, label: str) -> None:
                job.stages["synth"].completed_items = done
                job.stages["synth"].total_items = total
                job.stages["synth"].detail = label
                pct = 58 + int((done / max(total, 1)) * 34)
                job.progress_percent = min(92, pct)
                job.current_detail = f"Stage 4/5 (Kokoro-82M L4 GPU): {done}/{total} segments"
                _save_job()

            _, s_stats = run_synthesizer(ws, cfg.synthesizer, on_progress=_on_synth)
            storage.sync_workspace_up(job_id, ws.root)

            job.stages["synth"].status = "completed"
            job.stages["synth"].completed_items = total_chunks
            job.stages["synth"].completed_at = utc_now_iso()
            job.stages["synth"].detail = (
                f"{s_stats.synthesized} synthesized, {s_stats.skipped_cached} cached"
            )
            job.progress_percent = 92
            _save_job(force=True)

            # Stage 5: Package chaptered .m4b audiobook with FFmpeg
            job.state = "packaging"
            job.current_detail = "Stage 5/5: Stitching WAVs & encoding chaptered .m4b with FFmpeg..."
            job.stages["build"].status = "running"
            job.stages["build"].started_at = utc_now_iso()
            _save_job(force=True)

            suffix = "_preview" if opts.mode == "preview" else ""
            output_filename = f"{job.book_slug}{suffix}.m4b"
            local_m4b = tmp_root / output_filename
            pkg = package_m4b(
                ws,
                cfg.packager,
                output_path=local_m4b,
                title=opts.title,
                author=opts.author,
            )

            uploaded_bytes = storage.upload_output_file(job_id, output_filename, pkg.output_path)

            job.stages["build"].status = "completed"
            job.stages["build"].completed_items = 1
            job.stages["build"].total_items = 1
            job.stages["build"].completed_at = utc_now_iso()
            job.stages["build"].detail = f"Encoded {output_filename} ({uploaded_bytes:,} bytes)"
            job.chapters = [
                ChapterMarker(
                    chapter_index=ch.chapter_index,
                    title=ch.title,
                    start_ms=ch.start_ms,
                    end_ms=ch.end_ms,
                )
                for ch in pkg.chapters
            ]
            job.total_duration_ms = pkg.total_duration_ms
            job.output_filename = output_filename
            job.output_size_bytes = uploaded_bytes
            job.state = "completed"
            job.progress_percent = 100
            job.current_detail = (
                f"Audiobook ready: {output_filename} ({pkg.chapter_count} chapter(s))"
            )
            job.completed_at = utc_now_iso()
            _save_job(force=True)
            logger.info("Job %s completed successfully -> %s", job_id, output_filename)
            return job

        except Exception as exc:
            logger.exception("Job %s failed", job_id)
            for snap in job.stages.values():
                if snap.status == "running":
                    snap.status = "failed"
                    snap.detail = str(exc)[:300]
            job.state = "failed"
            job.error = str(exc)
            job.current_detail = f"Failed: {str(exc)[:240]}"
            storage.save_job(job)
            raise


def main() -> None:
    job_id = os.environ.get("CODE2AUDIO_JOB_ID", "").strip()
    if not job_id:
        logger.error("CODE2AUDIO_JOB_ID environment variable is required.")
        sys.exit(2)
    storage = _build_storage()
    execute_job(job_id, storage)


if __name__ == "__main__":
    main()
