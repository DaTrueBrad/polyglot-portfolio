"""Tests for Stage 1 (parser) and Stage 2 (chunker)."""

from pathlib import Path

from code2audio.config import ChunkerConfig, ParserConfig
from code2audio.stages.chunker import chunk_markdown, run_chunker, split_prose_sentences
from code2audio.stages.parser import merge_adjacent_code_blocks, parse_pdf
from code2audio.utils.workspace import WorkspacePaths


def test_merge_adjacent_code_blocks_across_page_break() -> None:
    md = (
        "Intro paragraph.\n\n"
        "```python\n"
        "def part_one():\n"
        "    return 1\n"
        "```\n\n"
        "<!-- page break -->\n\n"
        "```python\n"
        "def part_two():\n"
        "    return 2\n"
        "```\n\n"
        "Outro paragraph.\n"
    )
    merged = merge_adjacent_code_blocks(md)
    assert merged.count("```python") == 1
    assert "def part_one():" in merged
    assert "def part_two():" in merged


def test_merge_adjacent_code_blocks_keeps_different_languages_separate() -> None:
    md = "```python\nx = 1\n```\n\n```rust\nlet x = 1;\n```\n"
    merged = merge_adjacent_code_blocks(md)
    assert "```python" in merged
    assert "```rust" in merged


def test_parse_pdf_with_mock_docling_and_figures(tmp_path: Path) -> None:
    fake_pdf = tmp_path / "sample.pdf"
    fake_pdf.write_bytes(b"%PDF-1.4\n")
    ws = WorkspacePaths(root=tmp_path / "ws")

    class _FakeImg:
        def save(self, path: str, format: str = "PNG") -> None:
            Path(path).write_bytes(b"\x89PNG\r\n\x1a\n")

    class _FakeItem:
        label = "picture"

        def get_image(self, _doc: object) -> _FakeImg:
            return _FakeImg()

    class _FakeDoc:
        def export_to_markdown(self) -> str:
            return (
                "# Chapter 1\n\n"
                "Here is a diagram:\n\n"
                "<!-- image -->\n\n"
                "```rust\nlet a = 1;\n```\n\n"
                "```rust\nlet b = 2;\n```\n"
            )

        def iterate_items(self) -> list[tuple[_FakeItem, int]]:
            return [(_FakeItem(), 0)]

    class _FakeResult:
        document = _FakeDoc()

    class _FakeConverter:
        def convert(self, _path: str) -> _FakeResult:
            return _FakeResult()

    out_md = parse_pdf(
        fake_pdf,
        ws,
        ParserConfig(extract_figures=True, merge_adjacent_code_blocks=True),
        converter_factory=lambda _cfg: _FakeConverter(),
    )
    text = out_md.read_text(encoding="utf-8")
    assert "![Figure 1](01_figures/fig_0001.png)" in text
    assert (ws.root / "01_figures" / "fig_0001.png").exists()
    assert text.count("```rust") == 1


def test_split_prose_sentences_respects_bounds() -> None:
    sentences = [f"Sentence number {i} explains distributed consensus clearly." for i in range(25)]
    para = " ".join(sentences)
    parts = split_prose_sentences(para, min_chars=200, max_chars=300)
    assert len(parts) >= 4
    for part in parts[:-1]:
        assert len(part) <= 300


def test_chunk_markdown_tracks_chapters_context_tables_and_figures(tmp_path: Path) -> None:
    md = """# Chapter One: Concurrency

First paragraph introducing locks and `x != y`.

Second paragraph setting up the code example.

```rust
fn increment(v: &mut i32) {
    *v += 1;
}
```

Paragraph explaining why mutable references prevent data races.

| Strategy | Throughput | Latency |
| --- | --- | --- |
| Mutex | Medium | Low |
| Channel | High | Medium |

Paragraph summarizing the table trade-offs.

![Figure 1](01_figures/fig_0001.png)

# Chapter Two: Storage

Storage engines balance read/write amplification with O(log n) lookups.
"""
    manifest = chunk_markdown(md, book_slug="systems_book", config=ChunkerConfig())
    kinds = [c.kind for c in manifest.chunks]
    assert "heading" in kinds
    assert "prose" in kinds
    assert "code" in kinds
    assert "table" in kinds
    assert "figure" in kinds
    assert manifest.chapter_indices() == [0, 1]

    code_chunk = next(c for c in manifest.chunks if c.kind == "code")
    assert code_chunk.language == "rust"
    assert code_chunk.context_before is not None
    assert "First paragraph" in code_chunk.context_before
    assert "Second paragraph" in code_chunk.context_before
    assert code_chunk.context_after is not None
    assert "mutable references" in code_chunk.context_after
    assert code_chunk.spoken_text is None

    table_chunk = next(c for c in manifest.chunks if c.kind == "table")
    assert "| Strategy | Throughput | Latency |" in table_chunk.raw_text
    assert table_chunk.context_before is not None
    assert table_chunk.context_after is not None

    fig_chunk = next(c for c in manifest.chunks if c.kind == "figure")
    assert fig_chunk.image_path == "01_figures/fig_0001.png"

    ch2_prose = next(c for c in manifest.chunks if c.chapter_index == 1 and c.kind == "prose")
    assert "big O of log n" in (ch2_prose.spoken_text or "")

    # Verify run_chunker writes 02_chunks.json cleanly
    ws = WorkspacePaths(root=tmp_path / "systems_book")
    ws.ensure_dirs()
    ws.parsed_md.write_text(md, encoding="utf-8")
    saved = run_chunker(ws, ChunkerConfig())
    assert ws.chunks_json.exists()
    assert len(saved.chunks) == len(manifest.chunks)


def test_chunk_markdown_collapses_front_and_back_matter() -> None:
    md = """## The Pragmatic Programmer

Copyright 2019 Pearson Education. All rights reserved. ISBN 978-0-13-595705-9.

## Praise for The Pragmatic Programmer

This book changed my software engineering career.

## Preface to the Second Edition

Twenty years after the first edition, we updated our advice for modern developers.

## 1. A Pragmatic Philosophy

Great developers take responsibility for their craft and communicate clearly.

## 2. A Pragmatic Approach

Good design is easier to change than bad design.

## A1. Bibliography

Hunt, Andrew, and David Thomas. 1999. The Pragmatic Programmer.

## A2. Possible Answers to the Exercises

Exercise 1: Use orthogonality to decouple modules.
"""
    manifest = chunk_markdown(
        md,
        book_slug="pragmatic",
        config=ChunkerConfig(chapter_heading_level=2),
    )
    assert manifest.chunks[0].kind == "front_matter"
    assert manifest.chunks[0].chapter_title == "Book Overview"
    assert manifest.chunks[0].is_llm_narrated is True
    assert manifest.chunks[0].is_technical_signpost is False
    assert "Copyright 2019" in manifest.chunks[0].raw_text

    assert manifest.chunks[1].kind == "heading"
    assert manifest.chunks[1].raw_text == "1. A Pragmatic Philosophy"

    assert manifest.chunks[-1].kind == "back_matter"
    assert manifest.chunks[-1].chapter_title == "Closing Note"
    assert manifest.chunks[-1].is_llm_narrated is True
    assert manifest.chunks[-1].is_technical_signpost is False
    assert "Bibliography" in manifest.chunks[-1].raw_text
    assert all("Exercise 1" not in c.raw_text for c in manifest.chunks[:-1])
