"""Stage 4: Local neural TTS synthesis via Kokoro-82M -> 04_audio/*.wav."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Iterable, Optional

from code2audio.config import SynthesizerConfig, resolve_asset_path
from code2audio.models import BookManifest, Chunk
from code2audio.utils.audio import (
    get_wav_duration_ms,
    wrap_with_chimes,
    write_wav_pcm16,
)
from code2audio.utils.vram import release_torch_cuda_cache
from code2audio.utils.workspace import WorkspacePaths, load_manifest, save_manifest

logger = logging.getLogger(__name__)

ProgressCallback = Callable[[int, int, str], None]


@dataclass
class SynthesisStats:
    total_chunks: int = 0
    synthesized: int = 0
    skipped_cached: int = 0
    total_duration_ms: int = 0


def _build_default_kokoro_pipeline(config: SynthesizerConfig) -> Any:
    """Lazy-load Kokoro KPipeline on GPU (or configured device)."""
    try:
        from kokoro import KPipeline  # type: ignore[import-not-found]
    except ImportError as exc:
        raise RuntimeError(
            "Kokoro is not installed. Run `uv sync` on your target machine to install it."
        ) from exc

    kwargs: dict[str, Any] = {"lang_code": config.lang_code}
    if config.device:
        kwargs["device"] = config.device
    return KPipeline(**kwargs)


def _to_float_list(audio_segment: Any) -> list[float]:
    """Convert a Kokoro audio tensor / ndarray / sequence to a flat Python float list."""
    if hasattr(audio_segment, "detach"):
        audio_segment = audio_segment.detach().cpu().numpy()
    if hasattr(audio_segment, "reshape"):
        return audio_segment.reshape(-1).tolist()
    return [float(x) for x in audio_segment]


def _synthesize_text(pipeline: Any, text: str, *, voice: str, speed: float) -> list[float]:
    """Run Kokoro pipeline on text and concatenate all yielded audio segments."""
    samples: list[float] = []
    generator: Iterable[tuple[Any, Any, Any]] = pipeline(text, voice=voice, speed=speed)
    for _graphemes, _phonemes, audio in generator:
        if audio is not None:
            samples.extend(_to_float_list(audio))
    return samples


def _select_voice(chunk: Chunk, config: SynthesizerConfig) -> str:
    if chunk.is_technical_signpost and config.signpost_mode in ("voice", "both"):
        return config.code_voice
    return config.voice


def _should_apply_chimes(chunk: Chunk, config: SynthesizerConfig) -> bool:
    return chunk.is_technical_signpost and config.signpost_mode in ("chimes", "both")


def run_synthesizer(
    workspace: WorkspacePaths,
    config: SynthesizerConfig,
    *,
    force: bool = False,
    pipeline_factory: Optional[Callable[[SynthesizerConfig], Any]] = None,
    on_progress: Optional[ProgressCallback] = None,
) -> tuple[BookManifest, SynthesisStats]:
    """Synthesize all chunks in `03_script.json` into `04_audio/*.wav`."""
    if not workspace.script_json.exists():
        raise FileNotFoundError(
            f"Narration script not found at {workspace.script_json}. Run Stage 3 (`narrate`) first."
        )

    workspace.ensure_dirs()
    manifest = load_manifest(workspace.script_json)
    stats = SynthesisStats(total_chunks=len(manifest.chunks))

    start_chime = resolve_asset_path(config.code_start_chime)
    end_chime = resolve_asset_path(config.code_end_chime)
    if config.signpost_mode in ("chimes", "both"):
        if not start_chime.exists():
            logger.warning("Start chime not found at %s; proceeding without it.", start_chime)
            start_chime = None  # type: ignore[assignment]
        if not end_chime.exists():
            logger.warning("End chime not found at %s; proceeding without it.", end_chime)
            end_chime = None  # type: ignore[assignment]

    pipeline: Any = None
    factory = pipeline_factory or _build_default_kokoro_pipeline

    def _get_pipeline() -> Any:
        nonlocal pipeline
        if pipeline is None:
            pipeline = factory(config)
        return pipeline

    # Identify chunks needing synthesis so we don't even load Kokoro if everything is cached
    idx = 0
    total = len(manifest.chunks)
    checkpoint_counter = 0

    try:
        while idx < total:
            chunk = manifest.chunks[idx]
            seq_num = idx + 1
            rel_audio = f"{seq_num:04d}_{chunk.kind}.wav"
            out_path = workspace.audio_dir / rel_audio

            # Skip if already synthesized and present on disk
            if not force and chunk.audio_path and (workspace.audio_dir / chunk.audio_path).exists():
                existing_path = workspace.audio_dir / chunk.audio_path
                if not chunk.duration_ms:
                    chunk.duration_ms = get_wav_duration_ms(existing_path)
                stats.skipped_cached += 1
                stats.total_duration_ms += chunk.duration_ms
                if on_progress:
                    on_progress(seq_num, total, f"{chunk.chunk_id} (cached wav)")
                idx += 1
                continue

            spoken = (chunk.spoken_text or "").strip()
            if not spoken:
                logger.warning("Chunk %s has empty spoken_text; skipping audio.", chunk.chunk_id)
                idx += 1
                continue

            # Optional V2 batched prose synthesis for consecutive short prose chunks
            if (
                config.batch_prose_chars > 0
                and chunk.kind == "prose"
                and len(spoken) < config.batch_prose_chars
            ):
                batch_indices = [idx]
                batch_len = len(spoken)
                j = idx + 1
                while j < total:
                    nxt = manifest.chunks[j]
                    nxt_spoken = (nxt.spoken_text or "").strip()
                    already_cached = (
                        not force
                        and nxt.audio_path
                        and (workspace.audio_dir / nxt.audio_path).exists()
                    )
                    if (
                        nxt.kind == "prose"
                        and nxt.chapter_index == chunk.chapter_index
                        and not already_cached
                        and nxt_spoken
                        and batch_len + 2 + len(nxt_spoken) <= config.batch_prose_chars
                    ):
                        batch_indices.append(j)
                        batch_len += 2 + len(nxt_spoken)
                        j += 1
                    else:
                        break

                if len(batch_indices) > 1:
                    joined = "\n\n".join(
                        (manifest.chunks[k].spoken_text or "").strip() for k in batch_indices
                    )
                    pipe = _get_pipeline()
                    segments = [
                        _to_float_list(audio)
                        for _g, _p, audio in pipe(
                            joined, voice=config.voice, speed=config.speed, split_pattern=r"\n\n+"
                        )
                        if audio is not None
                    ]
                    if len(segments) == len(batch_indices):
                        for k, seg_samples in zip(batch_indices, segments):
                            c = manifest.chunks[k]
                            c_rel = f"{k + 1:04d}_{c.kind}.wav"
                            c_path = workspace.audio_dir / c_rel
                            dur = write_wav_pcm16(c_path, seg_samples, sample_rate=config.sample_rate)
                            c.audio_path = c_rel
                            c.duration_ms = dur
                            stats.synthesized += 1
                            stats.total_duration_ms += dur
                            checkpoint_counter += 1
                            if on_progress:
                                on_progress(k + 1, total, f"{c.chunk_id} (batched prose)")
                        if checkpoint_counter >= 10:
                            save_manifest(manifest, workspace.script_json)
                            checkpoint_counter = 0
                        idx = batch_indices[-1] + 1
                        continue
                    # Fall through to single-chunk synthesis if segment count didn't align 1:1

            pipe = _get_pipeline()
            voice = _select_voice(chunk, config)
            speech_samples = _synthesize_text(pipe, spoken, voice=voice, speed=config.speed)

            if _should_apply_chimes(chunk, config):
                speech_samples = wrap_with_chimes(
                    speech_samples,
                    sample_rate=config.sample_rate,
                    start_chime=start_chime,
                    end_chime=end_chime,
                    padding_ms=config.chime_padding_ms,
                )

            duration_ms = write_wav_pcm16(
                out_path, speech_samples, sample_rate=config.sample_rate
            )
            chunk.audio_path = rel_audio
            chunk.duration_ms = duration_ms
            stats.synthesized += 1
            stats.total_duration_ms += duration_ms
            checkpoint_counter += 1

            if checkpoint_counter >= 10:
                save_manifest(manifest, workspace.script_json)
                checkpoint_counter = 0

            if on_progress:
                on_progress(seq_num, total, f"{chunk.chunk_id} ({voice})")
            idx += 1

        save_manifest(manifest, workspace.script_json)
    finally:
        if pipeline is not None:
            del pipeline
            release_torch_cuda_cache()

    return manifest, stats
