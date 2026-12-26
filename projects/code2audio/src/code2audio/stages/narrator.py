"""Stage 3: Gemini API narration for code blocks, tables, figures, and book matter."""

from __future__ import annotations

import base64
import logging
import mimetypes
import time
from dataclasses import dataclass
from typing import Callable, Optional

import httpx

from code2audio.config import NarratorConfig
from code2audio.models import BookManifest, Chunk
from code2audio.utils.normalizer import normalize_for_speech, sanitize_llm_narration
from code2audio.utils.workspace import WorkspacePaths, load_manifest, save_manifest

logger = logging.getLogger(__name__)

ProgressCallback = Callable[[int, int, str], None]


@dataclass
class NarrationStats:
    total_chunks: int = 0
    llm_generated: int = 0
    llm_cached: int = 0
    prose_passthrough: int = 0
    model_used: str = ""


def build_user_prompt(chunk: Chunk) -> str:
    """Build the context-rich user prompt for a Gemini-narrated chunk."""
    if chunk.kind == "front_matter":
        return (
            f"Front matter excerpt:\n{chunk.raw_text}\n\n"
            "Write a crisp 30-to-60 second spoken audiobook introduction and synopsis, "
            "then transition cleanly into the book."
        )

    if chunk.kind == "back_matter":
        return (
            f"Back matter excerpt:\n{chunk.raw_text}\n\n"
            "Write a brief 1-to-2 sentence spoken closing outro for the audiobook."
        )

    sections: list[str] = [f"Chapter: {chunk.chapter_title}"]

    if chunk.context_before:
        sections.append(f"Preceding context:\n{chunk.context_before}")

    if chunk.kind == "code":
        lang_label = chunk.language or "unspecified"
        sections.append(
            f"Code block (language: {lang_label}):\n```{chunk.language or ''}\n{chunk.raw_text}\n```"
        )
    elif chunk.kind == "table":
        sections.append(f"Markdown table:\n{chunk.raw_text}")
    elif chunk.kind == "figure":
        sections.append(f"Figure caption / alt text:\n{chunk.raw_text}")

    if chunk.context_after:
        sections.append(f"Following context:\n{chunk.context_after}")

    if chunk.kind == "code":
        sections.append("Explain this code block naturally for an audiobook listener.")
    elif chunk.kind == "table":
        sections.append("Summarize this table naturally for an audiobook listener.")
    else:
        sections.append("Describe this technical diagram naturally for an audiobook listener.")

    return "\n\n".join(sections)


def _system_prompt_for_chunk(chunk: Chunk, config: NarratorConfig) -> str:
    if chunk.kind == "table":
        return config.table_system_prompt
    if chunk.kind == "figure":
        return config.figure_system_prompt
    if chunk.kind == "front_matter":
        return config.front_matter_system_prompt
    if chunk.kind == "back_matter":
        return config.back_matter_system_prompt
    return config.code_system_prompt


def _extract_gemini_text(data: dict[str, object]) -> str:
    """Extract concatenated text parts from a Gemini generateContent response."""
    candidates = data.get("candidates")
    if not isinstance(candidates, list) or not candidates:
        return ""
    first = candidates[0]
    if not isinstance(first, dict):
        return ""
    content = first.get("content")
    if not isinstance(content, dict):
        return ""
    parts = content.get("parts")
    if not isinstance(parts, list):
        return ""
    texts = [
        str(part.get("text", "")).strip()
        for part in parts
        if isinstance(part, dict) and part.get("text")
    ]
    return "\n".join(t for t in texts if t).strip()


def _call_gemini_generate(
    *,
    client: httpx.Client,
    base_url: str,
    api_key: str,
    model: str,
    system_prompt: str,
    user_prompt: str,
    temperature: float,
    max_retries: int,
    inline_images: Optional[list[tuple[str, str]]] = None,
) -> str:
    """Call Gemini REST generateContent with retries and return the narration text."""
    clean_model = model.removeprefix("models/")
    endpoint = f"{base_url.rstrip('/')}/models/{clean_model}:generateContent"

    user_parts: list[dict[str, object]] = [{"text": user_prompt}]
    if inline_images:
        for mime_type, b64_data in inline_images:
            user_parts.append(
                {
                    "inline_data": {
                        "mime_type": mime_type,
                        "data": b64_data,
                    }
                }
            )

    payload: dict[str, object] = {
        "system_instruction": {"parts": [{"text": system_prompt}]},
        "contents": [{"role": "user", "parts": user_parts}],
        "generationConfig": {"temperature": temperature},
    }
    headers = {
        "Content-Type": "application/json",
        "x-goog-api-key": api_key,
    }

    last_error: Optional[Exception] = None
    for attempt in range(1, max_retries + 1):
        try:
            response = client.post(endpoint, headers=headers, json=payload)
            if response.status_code in (429, 500, 502, 503, 504):
                retry_after = response.headers.get("Retry-After")
                response.raise_for_status()
            response.raise_for_status()
            data = response.json()
            text = _extract_gemini_text(data)
            if not text:
                raise ValueError(f"Gemini returned an empty response for model '{clean_model}'.")
            return text
        except (httpx.HTTPError, ValueError) as exc:
            last_error = exc
            # Do not retry client errors like 400/401/403/404
            if isinstance(exc, httpx.HTTPStatusError) and exc.response.status_code in (
                400,
                401,
                403,
                404,
            ):
                raise RuntimeError(
                    f"Gemini API error ({exc.response.status_code}) for model '{clean_model}': "
                    f"{exc.response.text[:400]}"
                ) from exc

            if attempt < max_retries:
                backoff = min(2.0 ** (attempt - 1), 16.0)
                if isinstance(exc, httpx.HTTPStatusError):
                    retry_hdr = exc.response.headers.get("Retry-After")
                    if retry_hdr and retry_hdr.isdigit():
                        backoff = min(float(retry_hdr), 30.0)
                logger.warning(
                    "Gemini request failed (attempt %d/%d): %s. Retrying in %.1fs...",
                    attempt,
                    max_retries,
                    exc,
                    backoff,
                )
                time.sleep(backoff)

    raise RuntimeError(
        f"Gemini narration failed after {max_retries} attempt(s) at {endpoint}: {last_error}"
    ) from last_error


def _load_existing_cache(workspace: WorkspacePaths) -> dict[str, Chunk]:
    """Load previously narrated chunks keyed by content_hash from 03_script.json."""
    if not workspace.script_json.exists():
        return {}
    try:
        prev = load_manifest(workspace.script_json)
    except Exception as exc:
        logger.warning("Could not load existing %s for caching: %s", workspace.script_json, exc)
        return {}
    return {c.content_hash: c for c in prev.chunks if c.spoken_text}


def run_narrator(
    workspace: WorkspacePaths,
    config: NarratorConfig,
    *,
    force_code: bool = False,
    client: Optional[httpx.Client] = None,
    on_progress: Optional[ProgressCallback] = None,
) -> tuple[BookManifest, NarrationStats]:
    """Read `02_chunks.json`, narrate code/table/figure chunks via Gemini API, and write `03_script.json`."""
    if not workspace.chunks_json.exists():
        raise FileNotFoundError(
            f"Chunk manifest not found at {workspace.chunks_json}. Run Stage 2 (`chunk`) first."
        )

    manifest = load_manifest(workspace.chunks_json)
    cache = _load_existing_cache(workspace)
    stats = NarrationStats(total_chunks=len(manifest.chunks), model_used=config.model)

    own_client = client is None
    http = client or httpx.Client(timeout=config.timeout_seconds)
    api_key: Optional[str] = None
    unsaved_llm_count = 0

    try:
        for idx, chunk in enumerate(manifest.chunks, start=1):
            if not chunk.is_llm_narrated:
                if not chunk.spoken_text:
                    chunk.spoken_text = normalize_for_speech(chunk.raw_text)
                cached = cache.get(chunk.content_hash)
                if cached is not None and cached.spoken_text == chunk.spoken_text:
                    chunk.audio_path = cached.audio_path
                    chunk.duration_ms = cached.duration_ms
                stats.prose_passthrough += 1
                if on_progress:
                    on_progress(idx, stats.total_chunks, f"{chunk.chunk_id} ({chunk.kind})")
                continue

            # Check content_hash cache unless --force-code was requested
            cached = cache.get(chunk.content_hash)
            if not force_code and cached is not None and cached.spoken_text:
                chunk.spoken_text = cached.spoken_text
                chunk.audio_path = cached.audio_path
                chunk.duration_ms = cached.duration_ms
                stats.llm_cached += 1
                if on_progress:
                    on_progress(idx, stats.total_chunks, f"{chunk.chunk_id} (cached {chunk.kind})")
                continue

            # Resolve API key lazily so fully cached runs work offline
            if api_key is None:
                api_key = config.resolve_api_key()

            # Gemini models are natively multimodal; allow optional vision_model override
            model = config.model
            inline_images: Optional[list[tuple[str, str]]] = None
            if chunk.kind == "figure" and chunk.image_path:
                figures_root = workspace.figures_dir.resolve()
                img_file = (workspace.root / chunk.image_path).resolve()
                if not img_file.is_relative_to(figures_root) or img_file.suffix.lower() != ".png":
                    raise ValueError(
                        f"Rejected out-of-workspace figure path: {chunk.image_path!r}"
                    )
                if img_file.is_file():
                    if config.vision_model:
                        model = config.vision_model
                    mime, _ = mimetypes.guess_type(str(img_file))
                    mime_type = mime or "image/png"
                    inline_images = [
                        (mime_type, base64.b64encode(img_file.read_bytes()).decode("ascii"))
                    ]

            raw_narration = _call_gemini_generate(
                client=http,
                base_url=config.gemini_api_base_url,
                api_key=api_key,
                model=model,
                system_prompt=_system_prompt_for_chunk(chunk, config),
                user_prompt=build_user_prompt(chunk),
                temperature=config.temperature,
                max_retries=config.max_retries,
                inline_images=inline_images,
            )
            chunk.spoken_text = sanitize_llm_narration(raw_narration)
            # Invalidate prior audio if spoken text was regenerated
            chunk.audio_path = None
            chunk.duration_ms = None

            stats.llm_generated += 1
            unsaved_llm_count += 1
            if unsaved_llm_count >= config.checkpoint_interval:
                save_manifest(manifest, workspace.script_json)
                unsaved_llm_count = 0

            if on_progress:
                on_progress(idx, stats.total_chunks, f"{chunk.chunk_id} (narrated {chunk.kind})")

        save_manifest(manifest, workspace.script_json)
    finally:
        if own_client:
            http.close()

    return manifest, stats
