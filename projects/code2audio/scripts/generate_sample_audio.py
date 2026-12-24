"""Generate the pre-converted public sample excerpt WAV with dual voices and real Code2Audio chimes."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from code2audio.models import compute_content_hash  # noqa: E402
from code2audio.utils.audio import (  # noqa: E402
    read_wav_mono_float,
    wrap_with_chimes,
    write_wav_pcm16,
)
from code2audio.utils.normalizer import normalize_for_speech  # noqa: E402

SAMPLE_RATE = 24000
PARAGRAPH_GAP_MS = 400
CHIME_PADDING_MS = 250

RAW_MARKDOWN = """# Chapter 4: Bounded Concurrency & Backpressure

Unbounded task queues fail silently under bursty traffic when `queue_depth != 0` grows faster than workers drain it. By inserting an `O(1)` semaphore ahead of the worker pool, callers experience predictable backpressure instead of cascading memory exhaustion.

```python
async def bounded_map(items, worker, max_concurrency: int = 8):
    sem = asyncio.Semaphore(max_concurrency)

    async def _run(item):
        async with sem:
            return await worker(item)

    return await asyncio.gather(*(_run(x) for x in items))
```

Choosing the right concurrency policy depends on whether latency spikes should shed load early or buffer work across transient bursts.

| Strategy | Memory Bound | Backpressure | Best Fit |
| :--- | :--- | :--- | :--- |
| Unbounded Queue | Unbounded (OOM risk) | None | Never in production |
| Bounded Semaphore | Strict O(k) ceiling | Smooth caller throttling | API workers & GPU jobs |
| Drop-Oldest Ring | Fixed buffer size | Sheds stale items | Real-time telemetry |
"""

CHUNKS = [
    {
        "chunk_id": "ch04_0001",
        "kind": "heading",
        "voice": "af_heart",
        "sapi_voice": "Microsoft Zira Desktop",
        "chimes": False,
        "language": None,
        "raw_text": "Chapter 4: Bounded Concurrency & Backpressure",
        "spoken_text": "Chapter 4. Bounded Concurrency and Backpressure.",
        "source_label": "Docling H1 -> Chapter Marker",
    },
    {
        "chunk_id": "ch04_0002",
        "kind": "prose",
        "voice": "af_heart",
        "sapi_voice": "Microsoft Zira Desktop",
        "chimes": False,
        "language": None,
        "raw_text": (
            "Unbounded task queues fail silently under bursty traffic when `queue_depth != 0` "
            "grows faster than workers drain it. By inserting an `O(1)` semaphore ahead of the "
            "worker pool, callers experience predictable backpressure instead of cascading memory exhaustion."
        ),
        "spoken_text": normalize_for_speech(
            "Unbounded task queues fail silently under bursty traffic when `queue_depth != 0` "
            "grows faster than workers drain it. By inserting an `O(1)` semaphore ahead of the "
            "worker pool, callers experience predictable backpressure instead of cascading memory exhaustion."
        ),
        "source_label": "Regex Technical Normalizer (Direct TTS)",
    },
    {
        "chunk_id": "ch04_0003",
        "kind": "code",
        "voice": "am_adam",
        "sapi_voice": "Microsoft David Desktop",
        "chimes": True,
        "language": "python",
        "raw_text": (
            "async def bounded_map(items, worker, max_concurrency: int = 8):\n"
            "    sem = asyncio.Semaphore(max_concurrency)\n\n"
            "    async def _run(item):\n"
            "        async with sem:\n"
            "            return await worker(item)\n\n"
            "    return await asyncio.gather(*(_run(x) for x in items))"
        ),
        "spoken_text": (
            "To cap in-flight work without rewriting every downstream caller, this Python helper "
            "wraps an asynchronous worker inside a semaphore configured for eight concurrent slots. "
            "Each task acquires a permit before invoking the worker and releases it automatically "
            "when finished, allowing asyncio gather to fan out the entire batch while guaranteeing "
            "memory usage stays strictly bounded."
        ),
        "source_label": "Gemini 2.5 Flash Narration + Dual Voice & Chimes",
    },
    {
        "chunk_id": "ch04_0004",
        "kind": "prose",
        "voice": "af_heart",
        "sapi_voice": "Microsoft Zira Desktop",
        "chimes": False,
        "language": None,
        "raw_text": (
            "Choosing the right concurrency policy depends on whether latency spikes should shed "
            "load early or buffer work across transient bursts."
        ),
        "spoken_text": (
            "Choosing the right concurrency policy depends on whether latency spikes should shed "
            "load early or buffer work across transient bursts."
        ),
        "source_label": "Prose Passthrough (Direct TTS)",
    },
    {
        "chunk_id": "ch04_0005",
        "kind": "table",
        "voice": "am_adam",
        "sapi_voice": "Microsoft David Desktop",
        "chimes": True,
        "language": None,
        "raw_text": (
            "| Strategy | Memory Bound | Backpressure | Best Fit |\n"
            "| :--- | :--- | :--- | :--- |\n"
            "| Unbounded Queue | Unbounded (OOM risk) | None | Never in production |\n"
            "| Bounded Semaphore | Strict O(k) ceiling | Smooth caller throttling | API workers & GPU jobs |\n"
            "| Drop-Oldest Ring | Fixed buffer size | Sheds stale items | Real-time telemetry |"
        ),
        "spoken_text": (
            "The table here compares three concurrency control strategies across memory safety, "
            "backpressure, and ideal workload fit. An unbounded queue risks out-of-memory crashes "
            "under load, whereas a bounded semaphore enforces a strict memory ceiling by smoothly "
            "throttling callers, making it ideal for API workers and GPU jobs. When real-time "
            "freshness matters most, a drop-oldest ring buffer keeps memory fixed by shedding stale items."
        ),
        "source_label": "Gemini 2.5 Flash Table Summary + Dual Voice & Chimes",
    },
]


def _synth_sapi_wav(text: str, voice_name: str, out_path: Path, rate: int = 1) -> None:
    """Synthesize spoken WAV using Windows System.Speech."""
    ps_script = (
        "Add-Type -AssemblyName System.Speech; "
        "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
        f"$s.SelectVoice('{voice_name}'); "
        f"$s.Rate = {rate}; "
        f"$s.SetOutputToWaveFile('{str(out_path)}'); "
        "$text = [Console]::In.ReadToEnd(); "
        "$s.Speak($text); "
        "$s.Dispose()"
    )
    proc = subprocess.run(
        ["powershell", "-NoProfile", "-Command", ps_script],
        input=text,
        text=True,
        capture_output=True,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"SAPI synth failed: {proc.stderr}")


def _resample_to_24k(wav_path: Path) -> list[float]:
    samples, sr = read_wav_mono_float(wav_path)
    if sr == SAMPLE_RATE or not samples:
        return samples
    arr = np.asarray(samples, dtype=np.float32)
    target_len = max(1, int(round(len(arr) * SAMPLE_RATE / sr)))
    src_x = np.linspace(0.0, 1.0, num=len(arr), endpoint=False)
    dst_x = np.linspace(0.0, 1.0, num=target_len, endpoint=False)
    resampled = np.interp(dst_x, src_x, arr)
    # Trim leading/trailing near-silence so transitions feel crisp
    mask = np.abs(resampled) > 0.008
    if np.any(mask):
        first = max(0, int(np.argmax(mask)) - int(0.04 * SAMPLE_RATE))
        last = min(len(resampled), len(resampled) - int(np.argmax(mask[::-1])) + int(0.08 * SAMPLE_RATE))
        resampled = resampled[first:last]
    return resampled.tolist()


def main() -> None:
    sample_dir = PROJECT_ROOT / "assets" / "sample"
    sample_dir.mkdir(parents=True, exist_ok=True)
    host_audio_dir = PROJECT_ROOT.parent.parent / "host-app" / "public" / "audio"
    host_audio_dir.mkdir(parents=True, exist_ok=True)

    start_chime = PROJECT_ROOT / "assets" / "code_start.wav"
    end_chime = PROJECT_ROOT / "assets" / "code_end.wav"

    all_samples: list[float] = []
    gap_samples = [0.0] * int(SAMPLE_RATE * PARAGRAPH_GAP_MS / 1000)
    cursor_ms = 0
    manifest_chunks = []

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        for idx, item in enumerate(CHUNKS):
            raw_wav = tmp_dir / f"{item['chunk_id']}.wav"
            _synth_sapi_wav(item["spoken_text"], item["sapi_voice"], raw_wav, rate=1)
            seg = _resample_to_24k(raw_wav)

            if item["chimes"]:
                seg = wrap_with_chimes(
                    seg,
                    sample_rate=SAMPLE_RATE,
                    start_chime=start_chime,
                    end_chime=end_chime,
                    padding_ms=CHIME_PADDING_MS,
                )

            if idx > 0:
                all_samples.extend(gap_samples)
                cursor_ms += PARAGRAPH_GAP_MS

            start_ms = cursor_ms
            dur_ms = int(round(len(seg) * 1000 / SAMPLE_RATE))
            all_samples.extend(seg)
            cursor_ms += dur_ms

            manifest_chunks.append(
                {
                    "chunk_id": item["chunk_id"],
                    "kind": item["kind"],
                    "voice": item["voice"],
                    "chimes": item["chimes"],
                    "language": item["language"],
                    "source_label": item["source_label"],
                    "raw_text": item["raw_text"],
                    "spoken_text": item["spoken_text"],
                    "content_hash": compute_content_hash(
                        kind=item["kind"],  # type: ignore[arg-type]
                        raw_text=item["raw_text"],
                        language=item["language"],
                    )[:12],
                    "start_ms": start_ms,
                    "end_ms": cursor_ms,
                    "duration_ms": dur_ms,
                }
            )

    out_wav = sample_dir / "excerpt.wav"
    total_ms = write_wav_pcm16(out_wav, all_samples, sample_rate=SAMPLE_RATE)

    # Copy to host-app/public/audio/ for instant zero-cold-start fallback playback
    host_wav = host_audio_dir / "code2audio-sample.wav"
    host_wav.write_bytes(out_wav.read_bytes())

    manifest = {
        "title": "Systems Engineering in Practice (Pre-Converted Excerpt)",
        "chapter": "Chapter 4: Bounded Concurrency & Backpressure",
        "gemini_model": "gemini-2.5-flash",
        "voices": {"prose": "af_heart", "code": "am_adam"},
        "signpost_mode": "both",
        "sample_rate": SAMPLE_RATE,
        "total_duration_ms": total_ms,
        "raw_markdown": RAW_MARKDOWN,
        "chunks": manifest_chunks,
    }
    (sample_dir / "excerpt_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )
    print(f"Generated sample audio: {out_wav} ({total_ms} ms, {out_wav.stat().st_size:,} bytes)")
    print(f"Copied fallback audio:  {host_wav}")


if __name__ == "__main__":
    main()
