"""Tests for Stage 3 (Gemini API narrator) and Stage 4 (synthesizer)."""

import json
from pathlib import Path

import httpx

from code2audio.config import ChunkerConfig, NarratorConfig, SynthesizerConfig
from code2audio.stages.chunker import run_chunker
from code2audio.stages.narrator import run_narrator
from code2audio.stages.synthesizer import run_synthesizer
from code2audio.utils.audio import get_wav_duration_ms
from code2audio.utils.workspace import WorkspacePaths


def _seed_workspace(tmp_path: Path) -> WorkspacePaths:
    ws = WorkspacePaths(root=tmp_path / "demo_book")
    ws.ensure_dirs()
    ws.figures_dir.mkdir(parents=True, exist_ok=True)
    (ws.figures_dir / "fig_0001.png").write_bytes(b"\x89PNG\r\n\x1a\nfake")
    ws.parsed_md.write_text(
        "# Chapter 1\n\n"
        "We begin with a simple retry loop.\n\n"
        "```python\n"
        "for _ in range(3):\n"
        "    connect()\n"
        "```\n\n"
        "This handles transient network failures.\n\n"
        "![Architecture diagram](01_figures/fig_0001.png)\n",
        encoding="utf-8",
    )
    run_chunker(ws, ChunkerConfig())
    return ws


def _gemini_response(text: str) -> httpx.Response:
    return httpx.Response(
        200,
        json={
            "candidates": [
                {
                    "content": {
                        "role": "model",
                        "parts": [{"text": text}],
                    }
                }
            ]
        },
    )


def test_gemini_narrator_caches_by_content_hash_and_sends_multimodal_figures(tmp_path: Path) -> None:
    ws = _seed_workspace(tmp_path)
    requests_log: list[dict[str, object]] = []

    def _handler(request: httpx.Request) -> httpx.Response:
        assert request.headers.get("x-goog-api-key") == "test-gemini-key"
        body = json.loads(request.content.decode("utf-8"))
        requests_log.append({"url": str(request.url), "body": body})
        parts = body["contents"][0]["parts"]
        has_image = any("inline_data" in p for p in parts)
        if has_image:
            return _gemini_response("The diagram illustrates the client connecting to the cluster.")
        return _gemini_response(
            "In this example, the author retries the connection up to three times."
        )

    transport = httpx.MockTransport(_handler)
    cfg = NarratorConfig(
        api_key="test-gemini-key",
        model="gemini-2.5-flash",
    )

    with httpx.Client(transport=transport) as client:
        manifest, stats = run_narrator(ws, cfg, client=client)

    assert stats.llm_generated == 2  # 1 code + 1 figure
    assert stats.llm_cached == 0
    assert stats.model_used == "gemini-2.5-flash"
    assert any(
        "gemini-2.5-flash:generateContent" in str(req["url"])
        and any("inline_data" in p for p in req["body"]["contents"][0]["parts"])  # type: ignore[index]
        for req in requests_log
    )
    assert all(c.spoken_text for c in manifest.chunks)

    # Second run should hit content_hash cache with zero new Gemini calls
    requests_log.clear()
    with httpx.Client(transport=transport) as client:
        _, stats2 = run_narrator(ws, cfg, client=client)
    assert stats2.llm_generated == 0
    assert stats2.llm_cached == 2
    assert requests_log == []

    # --force-code regenerates cached LLM chunks
    with httpx.Client(transport=transport) as client:
        _, stats3 = run_narrator(ws, cfg, force_code=True, client=client)
    assert stats3.llm_generated == 2


def test_synthesizer_dual_voice_chimes_and_resumability(tmp_path: Path) -> None:
    ws = _seed_workspace(tmp_path)

    def _handler(request: httpx.Request) -> httpx.Response:
        return _gemini_response("Spoken explanation for listener.")

    with httpx.Client(transport=httpx.MockTransport(_handler)) as client:
        run_narrator(ws, NarratorConfig(api_key="test-key"), client=client)

    voices_called: list[str] = []

    def _fake_pipeline(text: str, *, voice: str, speed: float = 1.0, split_pattern: str = "\n"):
        voices_called.append(voice)
        # Emit 0.2s of audio at 24 kHz (4800 samples)
        yield (text, "", [0.05] * 4800)

    cfg = SynthesizerConfig(
        voice="af_heart",
        code_voice="am_adam",
        signpost_mode="both",
        chime_padding_ms=250,
    )
    manifest, stats = run_synthesizer(ws, cfg, pipeline_factory=lambda _c: _fake_pipeline)

    assert stats.synthesized == len(manifest.chunks)
    assert stats.skipped_cached == 0
    assert "af_heart" in voices_called
    assert "am_adam" in voices_called

    # Code chunk should be longer than 200ms because it includes start/end chimes + 2x250ms padding
    code_chunk = next(c for c in manifest.chunks if c.kind == "code")
    assert code_chunk.audio_path is not None
    code_wav = ws.audio_dir / code_chunk.audio_path
    assert code_wav.exists()
    assert code_chunk.duration_ms == get_wav_duration_ms(code_wav)
    assert (code_chunk.duration_ms or 0) > 1000  # 300ms + 250ms + 200ms + 250ms + 300ms = ~1300ms

    # Re-running without --force skips all existing WAVs
    voices_called.clear()
    _, stats2 = run_synthesizer(ws, cfg, pipeline_factory=lambda _c: _fake_pipeline)
    assert stats2.synthesized == 0
    assert stats2.skipped_cached == len(manifest.chunks)
    assert voices_called == []
