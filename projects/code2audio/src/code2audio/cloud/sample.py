"""Pre-converted public technical excerpt loader for portfolio visitors."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from code2audio.config import resolve_asset_path


def get_sample_audio_path() -> Path:
    return resolve_asset_path("assets/sample/excerpt.wav")


def get_sample_manifest_path() -> Path:
    return resolve_asset_path("assets/sample/excerpt_manifest.json")


@lru_cache(maxsize=1)
def load_sample_excerpt() -> dict[str, Any]:
    """Load the pre-converted public sample manifest with exact chunk timestamps."""
    manifest_path = get_sample_manifest_path()
    if not manifest_path.exists():
        raise FileNotFoundError(
            f"Sample excerpt manifest not found at {manifest_path}. "
            "Run scripts/generate_sample_audio.py to generate it."
        )
    return json.loads(manifest_path.read_text(encoding="utf-8"))
