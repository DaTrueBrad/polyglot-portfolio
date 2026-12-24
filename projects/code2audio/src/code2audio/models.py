"""Core Pydantic data schemas for Code2Audio."""

from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from typing import Literal, Optional

from pydantic import BaseModel, Field

ChunkKind = Literal[
    "heading", "prose", "code", "table", "figure", "front_matter", "back_matter"
]


def compute_content_hash(
    *,
    kind: ChunkKind,
    raw_text: str,
    language: Optional[str] = None,
    context_before: Optional[str] = None,
    context_after: Optional[str] = None,
    image_path: Optional[str] = None,
) -> str:
    """Compute a deterministic SHA-256 hash for cache invalidation."""
    parts = [
        kind,
        language or "",
        raw_text,
        context_before or "",
        context_after or "",
        image_path or "",
    ]
    payload = "\x1f".join(parts).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


class Chunk(BaseModel):
    """A single ordered narration unit within a book."""

    chunk_id: str  # e.g., "ch03_0042"
    chapter_index: int  # 0-indexed chapter counter
    chapter_title: str  # Current top-level heading
    kind: ChunkKind
    language: Optional[str] = None  # e.g., "rust", "python", "sql" (for code chunks)
    raw_text: str  # Original Markdown content
    image_path: Optional[str] = None  # Relative path inside workspace (for figure chunks)
    context_before: Optional[str] = None  # 1-2 preceding paragraphs (for code/table/figure)
    context_after: Optional[str] = None  # 1 following paragraph (for code/table/figure)
    spoken_text: Optional[str] = None  # Normalized prose or LLM-generated narration
    audio_path: Optional[str] = None  # Relative path inside 04_audio/
    duration_ms: Optional[int] = None  # Exact .wav duration for chapter timestamps
    content_hash: str  # SHA-256 of raw_text + context for cache invalidation

    @property
    def is_llm_narrated(self) -> bool:
        """Whether this chunk requires LLM narration rather than direct reading."""
        return self.kind in ("code", "table", "figure", "front_matter", "back_matter")

    @property
    def is_technical_signpost(self) -> bool:
        """Whether this chunk should use secondary code voice and/or chimes."""
        return self.kind in ("code", "table", "figure")


class BookManifest(BaseModel):
    """Top-level persisted manifest for 02_chunks.json and 03_script.json."""

    book_slug: str
    title: str
    author: str = "Unknown Author"
    source_pdf: Optional[str] = None
    created_at: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    updated_at: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    chunks: list[Chunk] = Field(default_factory=list)

    def touch(self) -> None:
        """Update the last-modified timestamp."""
        self.updated_at = datetime.now(timezone.utc).isoformat()

    def chapter_indices(self) -> list[int]:
        """Return sorted unique chapter indices present in this manifest."""
        return sorted({c.chapter_index for c in self.chunks})

    def counts_by_kind(self) -> dict[str, int]:
        """Count chunks grouped by ChunkKind."""
        counts: dict[str, int] = {}
        for chunk in self.chunks:
            counts[chunk.kind] = counts.get(chunk.kind, 0) + 1
        return counts

    def total_duration_ms(self) -> int:
        """Sum of recorded audio durations across all synthesized chunks."""
        return sum(c.duration_ms or 0 for c in self.chunks)
