"""Tests for Stage 5 (real FFmpeg .m4b packaging) and Typer CLI commands."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest
from typer.testing import CliRunner

from code2audio.cli import app
from code2audio.config import ChunkerConfig, PackagerConfig, SynthesizerConfig
from code2audio.stages.chunker import run_chunker
from code2audio.stages.packager import package_m4b
from code2audio.stages.synthesizer import run_synthesizer
from code2audio.utils.workspace import WorkspacePaths, load_manifest, save_manifest


def _find_ffmpeg() -> str | None:
    for candidate in ("ffmpeg", "/opt/homebrew/bin/ffmpeg", "/usr/local/bin/ffmpeg"):
        found = shutil.which(candidate)
        if found:
            return found
    return None


def _find_ffprobe() -> str | None:
    for candidate in ("ffprobe", "/opt/homebrew/bin/ffprobe", "/usr/local/bin/ffprobe"):
        found = shutil.which(candidate)
        if found:
            return found
    return None


def test_package_m4b_end_to_end_with_real_ffmpeg(tmp_path: Path) -> None:
    ffmpeg = _find_ffmpeg()
    if not ffmpeg:
        pytest.skip("ffmpeg not installed in test environment")

    ws = WorkspacePaths(root=tmp_path / "clean_code")
    ws.ensure_dirs()
    ws.parsed_md.write_text(
        "# Chapter 1: Naming\n\n"
        "Good names reveal intent.\n\n"
        "# Chapter 2: Functions\n\n"
        "Functions should be small and do one thing.\n",
        encoding="utf-8",
    )
    manifest = run_chunker(ws, ChunkerConfig(), title="Clean Code", author="Robert Martin")
    save_manifest(manifest, ws.script_json)

    def _fake_pipeline(text: str, *, voice: str, speed: float = 1.0, split_pattern: str = "\n"):
        # 0.25s audio at 24 kHz
        yield (text, "", [0.02] * 6000)

    run_synthesizer(
        ws,
        SynthesizerConfig(signpost_mode="none"),
        pipeline_factory=lambda _c: _fake_pipeline,
    )

    out_m4b = tmp_path / "audiobooks" / "clean_code.m4b"
    result = package_m4b(
        ws,
        PackagerConfig(paragraph_gap_ms=200, chapter_gap_ms=500, bitrate="64k"),
        output_path=out_m4b,
        ffmpeg_bin=ffmpeg,
    )

    assert result.output_path.exists()
    assert result.output_path.stat().st_size > 0
    assert result.chapter_count == 2
    assert ws.concat_list.exists()
    assert ws.ffmetadata.exists()

    # Verify chapters embedded inside the .m4b container via ffprobe
    ffprobe = _find_ffprobe()
    if ffprobe:
        probe = subprocess.run(
            [
                ffprobe,
                "-v",
                "quiet",
                "-print_format",
                "json",
                "-show_chapters",
                "-show_format",
                str(out_m4b),
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        info = json.loads(probe.stdout)
        chapters = info.get("chapters", [])
        assert len(chapters) == 2
        assert chapters[0]["tags"]["title"] == "Chapter 1: Naming"
        assert chapters[1]["tags"]["title"] == "Chapter 2: Functions"
        assert info["format"]["tags"]["title"] == "Clean Code"


def test_cli_version_chunk_and_status(tmp_path: Path) -> None:
    runner = CliRunner()

    res_ver = runner.invoke(app, ["--version"])
    assert res_ver.exit_code == 0
    assert "code2audio" in res_ver.stdout

    ws = WorkspacePaths(root=tmp_path / "cli_book")
    ws.ensure_dirs()
    ws.parsed_md.write_text("# Intro\n\nHello world.\n", encoding="utf-8")

    res_chunk = runner.invoke(app, ["chunk", str(ws.root)])
    assert res_chunk.exit_code == 0
    assert ws.chunks_json.exists()
    loaded = load_manifest(ws.chunks_json)
    assert len(loaded.chunks) == 2

    res_status = runner.invoke(app, ["status", str(ws.root)])
    assert res_status.exit_code == 0
    assert "cli_book" in res_status.stdout
