"""Workspace directory management and atomic JSON persistence."""

from __future__ import annotations

import os
import re
import tempfile
from dataclasses import dataclass
from pathlib import Path

from code2audio.models import BookManifest


def slugify_book_name(name: str) -> str:
    """Convert a PDF filename or book title into a safe workspace directory slug."""
    stem = Path(name).stem if name.lower().endswith((".pdf", ".md", ".m4b")) else name
    slug = re.sub(r"[^a-zA-Z0-9]+", "_", stem.strip().lower()).strip("_")
    return slug or "book"


def title_from_slug(slug: str) -> str:
    """Derive a clean human-readable title from a book slug."""
    return " ".join(part.capitalize() for part in slug.split("_") if part) or "Untitled Book"


@dataclass(frozen=True)
class WorkspacePaths:
    """Standardized file layout for a single book workspace."""

    root: Path

    @property
    def book_slug(self) -> str:
        return self.root.name

    @property
    def parsed_md(self) -> Path:
        return self.root / "01_parsed.md"

    @property
    def figures_dir(self) -> Path:
        return self.root / "01_figures"

    @property
    def chunks_json(self) -> Path:
        return self.root / "02_chunks.json"

    @property
    def script_json(self) -> Path:
        return self.root / "03_script.json"

    @property
    def audio_dir(self) -> Path:
        return self.root / "04_audio"

    @property
    def concat_list(self) -> Path:
        return self.root / "concat_list.txt"

    @property
    def ffmetadata(self) -> Path:
        return self.root / "ffmetadata.txt"

    @property
    def default_m4b(self) -> Path:
        return self.root / f"{self.book_slug}.m4b"

    def ensure_dirs(self) -> None:
        self.root.mkdir(parents=True, exist_ok=True)
        self.audio_dir.mkdir(parents=True, exist_ok=True)


def write_text_atomic(path: Path, content: str) -> None:
    """Atomically write UTF-8 text via a temporary file in the same directory."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(content)
        os.replace(tmp_name, path)
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise


def save_manifest(manifest: BookManifest, path: Path) -> None:
    """Persist a BookManifest atomically as pretty-printed JSON."""
    manifest.touch()
    write_text_atomic(path, manifest.model_dump_json(indent=2) + "\n")


def load_manifest(path: Path) -> BookManifest:
    """Load a BookManifest from JSON."""
    if not path.exists():
        raise FileNotFoundError(f"Manifest file not found: {path}")
    return BookManifest.model_validate_json(path.read_text(encoding="utf-8"))
