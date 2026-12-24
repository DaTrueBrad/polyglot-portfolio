"""WAV audio I/O, silence synthesis, resampling, and chime signposting helpers."""

from __future__ import annotations

import struct
import wave
from pathlib import Path
from typing import Optional, Sequence

try:
    import numpy as np
except ImportError:  # pragma: no cover - fallback when numpy is unavailable
    np = None  # type: ignore[assignment]


def get_wav_duration_ms(path: Path) -> int:
    """Return the exact duration of a WAV file in milliseconds."""
    with wave.open(str(path), "rb") as wf:
        frames = wf.getnframes()
        rate = wf.getframerate()
    if rate <= 0:
        return 0
    return int(round((frames / rate) * 1000))


def _resample_linear(samples: list[float], src_rate: int, dst_rate: int) -> list[float]:
    if src_rate == dst_rate or not samples:
        return samples
    ratio = dst_rate / src_rate
    out_len = max(1, int(round(len(samples) * ratio)))
    out: list[float] = []
    last_idx = len(samples) - 1
    for i in range(out_len):
        pos = i / ratio
        lo = int(pos)
        hi = min(lo + 1, last_idx)
        frac = pos - lo
        out.append(samples[lo] * (1.0 - frac) + samples[hi] * frac)
    return out


def read_wav_mono_float(path: Path, target_rate: Optional[int] = None) -> tuple[list[float], int]:
    """Read a PCM WAV file into mono float samples in [-1.0, 1.0]."""
    with wave.open(str(path), "rb") as wf:
        channels = wf.getnchannels()
        sampwidth = wf.getsampwidth()
        rate = wf.getframerate()
        nframes = wf.getnframes()
        raw = wf.readframes(nframes)

    if sampwidth != 2:
        import soundfile as sf  # type: ignore[import-not-found]

        data, rate = sf.read(str(path), dtype="float32", always_2d=True)
        mono = data.mean(axis=1).tolist()
    else:
        total_ints = nframes * channels
        ints = struct.unpack(f"<{total_ints}h", raw)
        if channels == 1:
            mono = [v / 32768.0 for v in ints]
        else:
            mono = [
                sum(ints[i : i + channels]) / (channels * 32768.0)
                for i in range(0, total_ints, channels)
            ]

    if target_rate is not None and rate != target_rate:
        mono = _resample_linear(mono, rate, target_rate)
        rate = target_rate
    return mono, rate


def write_wav_pcm16(path: Path, samples: Sequence[float], sample_rate: int = 24000) -> int:
    """Write mono float samples in [-1.0, 1.0] to a 16-bit PCM WAV file.

    Returns exact duration in milliseconds.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    if np is not None and isinstance(samples, np.ndarray):
        arr = np.asarray(samples, dtype=np.float32).reshape(-1)
        clipped = np.clip(arr, -1.0, 1.0)
        pcm_bytes = (clipped * 32767.0).astype("<i2").tobytes()
        nframes = len(arr)
    else:
        pcm = [
            max(-32767, min(32767, int(round(max(-1.0, min(1.0, float(s))) * 32767.0))))
            for s in samples
        ]
        pcm_bytes = struct.pack(f"<{len(pcm)}h", *pcm)
        nframes = len(pcm)

    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm_bytes)

    return int(round((nframes / sample_rate) * 1000)) if sample_rate > 0 else 0


def generate_silence_wav(path: Path, duration_ms: int, sample_rate: int = 24000) -> int:
    """Write a mono 16-bit PCM WAV containing silence of the requested length."""
    nframes = max(1, int(round((duration_ms / 1000.0) * sample_rate)))
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(b"\x00\x00" * nframes)
    return int(round((nframes / sample_rate) * 1000))


def wrap_with_chimes(
    speech_samples: Sequence[float],
    *,
    sample_rate: int,
    start_chime: Optional[Path] = None,
    end_chime: Optional[Path] = None,
    padding_ms: int = 250,
) -> list[float]:
    """Prepend start chime and append end chime with silence padding around speech."""
    pad_samples = [0.0] * int(round((padding_ms / 1000.0) * sample_rate))
    combined: list[float] = []

    if start_chime is not None and start_chime.exists():
        chime_data, _ = read_wav_mono_float(start_chime, target_rate=sample_rate)
        combined.extend(chime_data)
        combined.extend(pad_samples)

    if np is not None and isinstance(speech_samples, np.ndarray):
        combined.extend(speech_samples.reshape(-1).tolist())
    else:
        combined.extend(float(x) for x in speech_samples)

    if end_chime is not None and end_chime.exists():
        combined.extend(pad_samples)
        chime_data, _ = read_wav_mono_float(end_chime, target_rate=sample_rate)
        combined.extend(chime_data)

    return combined
