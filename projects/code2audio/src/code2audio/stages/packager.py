"""Stage 5: FFmpeg audio stitching, chapter metadata generation, and .m4b packaging."""

from __future__ import annotations

import logging
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from code2audio.config import PackagerConfig
from code2audio.models import BookManifest
from code2audio.utils.audio import generate_silence_wav, get_wav_duration_ms
from code2audio.utils.workspace import WorkspacePaths, load_manifest, write_text_atomic

logger = logging.getLogger(__name__)


@dataclass
class ChapterSpan:
    chapter_index: int
    title: str
    start_ms: int
    end_ms: int


@dataclass
class PackageResult:
    output_path: Path
    chapter_count: int
    total_duration_ms: int
    chapters: list[ChapterSpan]


def _escape_ffmetadata_value(value: str) -> str:
    """Escape special characters required by FFmpeg's FFMETADATA1 specification."""
    return (
        value.replace("\\", "\\\\")
        .replace("=", "\\=")
        .replace(";", "\\;")
        .replace("#", "\\#")
        .replace("\r", " ")
        .replace("\n", " ")
    )


def _escape_concat_path(path: Path) -> str:
    """Format a path safely for FFmpeg's concat demuxer list."""
    escaped = str(path.resolve()).replace("'", "'\\''")
    return f"file '{escaped}'"


def build_ffmetadata(
    *,
    title: str,
    author: str,
    genre: str,
    chapters: list[ChapterSpan],
) -> str:
    """Render an FFMETADATA1 document containing global tags and chapter timestamps."""
    lines = [
        ";FFMETADATA1",
        f"title={_escape_ffmetadata_value(title)}",
        f"artist={_escape_ffmetadata_value(author)}",
        f"album={_escape_ffmetadata_value(title)}",
        f"genre={_escape_ffmetadata_value(genre)}",
        "",
    ]
    for chap in chapters:
        lines.extend(
            [
                "[CHAPTER]",
                "TIMEBASE=1/1000",
                f"START={chap.start_ms}",
                f"END={chap.end_ms}",
                f"title={_escape_ffmetadata_value(chap.title)}",
                "",
            ]
        )
    return "\n".join(lines)


def prepare_stitch_files(
    manifest: BookManifest,
    workspace: WorkspacePaths,
    config: PackagerConfig,
    *,
    title_override: Optional[str] = None,
    author_override: Optional[str] = None,
) -> tuple[Path, Path, list[ChapterSpan], int]:
    """Generate silence WAVs, `concat_list.txt`, and `ffmetadata.txt`.

    Returns `(concat_list_path, ffmetadata_path, chapters, total_duration_ms)`.
    """
    audio_chunks = [
        c for c in manifest.chunks if c.audio_path and (workspace.audio_dir / c.audio_path).exists()
    ]
    if not audio_chunks:
        raise ValueError(
            f"No synthesized WAV files found in {workspace.audio_dir}. Run Stage 4 (`synth`) first."
        )

    para_silence = workspace.audio_dir / "_silence_paragraph.wav"
    chap_silence = workspace.audio_dir / "_silence_chapter.wav"
    para_gap_ms = (
        generate_silence_wav(para_silence, config.paragraph_gap_ms, sample_rate=config.sample_rate)
        if config.paragraph_gap_ms > 0
        else 0
    )
    chap_gap_ms = (
        generate_silence_wav(chap_silence, config.chapter_gap_ms, sample_rate=config.sample_rate)
        if config.chapter_gap_ms > 0
        else 0
    )

    concat_lines: list[str] = []
    chapters: list[ChapterSpan] = []
    cursor_ms = 0
    active_chapter: Optional[ChapterSpan] = None

    for idx, chunk in enumerate(audio_chunks):
        wav_path = workspace.audio_dir / chunk.audio_path  # type: ignore[operator]
        dur_ms = chunk.duration_ms if chunk.duration_ms is not None else get_wav_duration_ms(wav_path)

        if idx > 0:
            is_new_chapter = (
                active_chapter is not None and chunk.chapter_index != active_chapter.chapter_index
            )
            if is_new_chapter:
                if chap_gap_ms > 0:
                    concat_lines.append(_escape_concat_path(chap_silence))
                    cursor_ms += chap_gap_ms
            else:
                if para_gap_ms > 0:
                    concat_lines.append(_escape_concat_path(para_silence))
                    cursor_ms += para_gap_ms

        if active_chapter is None or chunk.chapter_index != active_chapter.chapter_index:
            if active_chapter is not None:
                active_chapter.end_ms = max(active_chapter.end_ms, cursor_ms)
            active_chapter = ChapterSpan(
                chapter_index=chunk.chapter_index,
                title=chunk.chapter_title,
                start_ms=cursor_ms,
                end_ms=cursor_ms + dur_ms,
            )
            chapters.append(active_chapter)

        concat_lines.append(_escape_concat_path(wav_path))
        cursor_ms += dur_ms
        active_chapter.end_ms = cursor_ms

    write_text_atomic(workspace.concat_list, "\n".join(concat_lines) + "\n")

    metadata_text = build_ffmetadata(
        title=title_override or manifest.title,
        author=author_override or manifest.author or config.author,
        genre=config.genre,
        chapters=chapters,
    )
    write_text_atomic(workspace.ffmetadata, metadata_text)
    return workspace.concat_list, workspace.ffmetadata, chapters, cursor_ms


def package_m4b(
    workspace: WorkspacePaths,
    config: PackagerConfig,
    *,
    output_path: Optional[Path] = None,
    title: Optional[str] = None,
    author: Optional[str] = None,
    ffmpeg_bin: Optional[str] = None,
) -> PackageResult:
    """Concatenate synthesized WAVs and encode a chaptered `.m4b` audiobook using FFmpeg."""
    if not workspace.script_json.exists():
        raise FileNotFoundError(
            f"Narration script not found at {workspace.script_json}. Run Stage 4 (`synth`) first."
        )

    ffmpeg = ffmpeg_bin or shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError(
            "FFmpeg was not found on PATH. Install ffmpeg (e.g., `apt install ffmpeg` or `brew install ffmpeg`)."
        )

    manifest = load_manifest(workspace.script_json)
    concat_path, metadata_path, chapters, total_ms = prepare_stitch_files(
        manifest,
        workspace,
        config,
        title_override=title,
        author_override=author,
    )

    target = Path(output_path).resolve() if output_path else workspace.default_m4b.resolve()
    target.parent.mkdir(parents=True, exist_ok=True)

    cmd = [
        ffmpeg,
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-f",
        "concat",
        "-safe",
        "0",
        "-i",
        str(concat_path),
        "-i",
        str(metadata_path),
        "-map",
        "0:a",
        "-map_metadata",
        "1",
        "-map_chapters",
        "1",
        "-c:a",
        "aac",
        "-b:a",
        config.bitrate,
        "-ar",
        str(config.sample_rate),
        "-ac",
        str(config.channels),
        "-movflags",
        "+faststart",
        "-f",
        "ipod",
        str(target),
    ]

    logger.info("Running FFmpeg to build %s (%d chapters)", target, len(chapters))
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        raise RuntimeError(
            f"FFmpeg failed with exit code {proc.returncode}:\n{proc.stderr.strip()}"
        )

    return PackageResult(
        output_path=target,
        chapter_count=len(chapters),
        total_duration_ms=total_ms,
        chapters=chapters,
    )
