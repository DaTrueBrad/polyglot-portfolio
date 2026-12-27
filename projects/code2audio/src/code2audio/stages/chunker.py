"""Stage 2: Markdown AST parsing, content routing, and context windowing."""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from typing import Optional

from markdown_it import MarkdownIt
from markdown_it.token import Token

from code2audio.config import ChunkerConfig
from code2audio.models import BookManifest, Chunk, ChunkKind, compute_content_hash
from code2audio.utils.normalizer import normalize_for_speech
from code2audio.utils.workspace import WorkspacePaths, save_manifest, title_from_slug

logger = logging.getLogger(__name__)

_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+(?=[\"'(\[]?[A-Z0-9])")
_FIGURE_MD_RE = re.compile(r"^!\[(?P<alt>[^\]]*)\]\((?P<path>01_figures/fig_\d{4}\.png)\)$")


@dataclass
class _RawBlock:
    kind: ChunkKind
    raw_text: str
    chapter_index: int
    chapter_title: str
    language: Optional[str] = None
    image_path: Optional[str] = None


def split_prose_sentences(text: str, *, min_chars: int = 400, max_chars: int = 600) -> list[str]:
    """Split a long paragraph on sentence boundaries into ~min_chars..max_chars chunks."""
    cleaned = " ".join(text.split())
    if not cleaned:
        return []
    if len(cleaned) <= max_chars:
        return [cleaned]

    sentences = [s.strip() for s in _SENTENCE_SPLIT_RE.split(cleaned) if s.strip()]
    if not sentences:
        return [cleaned]

    chunks: list[str] = []
    current: list[str] = []
    current_len = 0

    for sentence in sentences:
        if len(sentence) > max_chars:
            if current:
                chunks.append(" ".join(current))
                current = []
                current_len = 0
            chunks.extend(_hard_wrap_sentence(sentence, max_chars=max_chars))
            continue

        projected = current_len + (1 if current else 0) + len(sentence)
        if current and projected > max_chars:
            chunks.append(" ".join(current))
            current = [sentence]
            current_len = len(sentence)
        else:
            current.append(sentence)
            current_len = projected

    if current:
        tail = " ".join(current)
        if (
            chunks
            and len(tail) < min_chars // 3
            and len(chunks[-1]) + 1 + len(tail) <= int(max_chars * 1.25)
        ):
            chunks[-1] = f"{chunks[-1]} {tail}"
        else:
            chunks.append(tail)

    return chunks


def _hard_wrap_sentence(sentence: str, *, max_chars: int) -> list[str]:
    """Fallback splitter for a single sentence longer than max_chars."""
    words = sentence.split()
    out: list[str] = []
    buf: list[str] = []
    buf_len = 0
    for word in words:
        projected = buf_len + (1 if buf else 0) + len(word)
        if buf and projected > max_chars:
            out.append(" ".join(buf))
            buf = [word]
            buf_len = len(word)
        else:
            buf.append(word)
            buf_len = projected
    if buf:
        out.append(" ".join(buf))
    return out


def _render_table_markdown(tokens: list[Token], start_idx: int) -> tuple[str, int]:
    """Reconstruct a GFM Markdown table from markdown-it tokens."""
    rows: list[list[str]] = []
    current_row: list[str] = []
    in_cell = False
    idx = start_idx + 1

    while idx < len(tokens):
        tok = tokens[idx]
        if tok.type == "table_close":
            break
        if tok.type == "tr_open":
            current_row = []
        elif tok.type == "tr_close":
            rows.append(current_row)
        elif tok.type in ("th_open", "td_open"):
            in_cell = True
        elif tok.type in ("th_close", "td_close"):
            in_cell = False
        elif tok.type == "inline" and in_cell:
            current_row.append(tok.content.strip().replace("\n", " "))
        idx += 1

    if not rows:
        return "", idx

    col_count = max(len(r) for r in rows)
    normalized_rows = [r + [""] * (col_count - len(r)) for r in rows]
    lines = ["| " + " | ".join(normalized_rows[0]) + " |"]
    lines.append("| " + " | ".join(["---"] * col_count) + " |")
    for row in normalized_rows[1:]:
        lines.append("| " + " | ".join(row) + " |")
    return "\n".join(lines), idx


_CHAPTER_MARKER_RE = re.compile(
    r"^(?:chapter\s+\d+|part\s+(?:\d+|[ivx]+)|postface|epilogue|appendix\s+\d+)\b",
    re.IGNORECASE,
)


def _sanitize_stray_tilde_fences(markdown: str) -> str:
    """Prevent inline or unclosed '~~~' lines from swallowing the rest of a document."""
    lines = markdown.splitlines()
    pure_tilde_indices = [i for i, ln in enumerate(lines) if re.match(r"^\s*~{3,}\s*$", ln)]
    out: list[str] = []
    in_tilde = False
    for i, ln in enumerate(lines):
        if re.match(r"^\s*~{3,}\s*$", ln):
            in_tilde = not in_tilde
            out.append(ln)
            continue
        if re.match(r"^\s*~{3,}\s+\S", ln):
            has_closer = any(idx > i for idx in pure_tilde_indices)
            if has_closer and not in_tilde:
                in_tilde = True
                out.append(ln)
            else:
                out.append(ln.lstrip().lstrip("~").strip())
            continue
        out.append(ln)
    return "\n".join(out)


def _extract_raw_blocks(markdown: str, chapter_heading_level: int) -> list[_RawBlock]:
    """Parse Markdown into an ordered list of typed raw blocks with chapter tracking."""
    markdown = _sanitize_stray_tilde_fences(markdown)
    md = MarkdownIt("commonmark").enable("table")
    tokens = md.parse(markdown)

    all_headings: list[tuple[int, str]] = []
    for i, t in enumerate(tokens):
        if t.type == "heading_open" and i + 1 < len(tokens) and tokens[i + 1].type == "inline":
            lvl = int(t.tag[1]) if len(t.tag) == 2 and t.tag[1].isdigit() else 1
            all_headings.append((lvl, tokens[i + 1].content.strip()))
    explicit_chapter_count = sum(
        1 for lvl, txt in all_headings if lvl <= chapter_heading_level and _CHAPTER_MARKER_RE.match(txt)
    )
    use_explicit_chapters = chapter_heading_level >= 2 and explicit_chapter_count >= 3

    blocks: list[_RawBlock] = []
    chapter_index = 0
    chapter_title = "Introduction"
    seen_chapter_heading = False
    seen_any_content = False

    idx = 0
    n = len(tokens)
    while idx < n:
        tok = tokens[idx]

        if tok.type == "heading_open":
            level = int(tok.tag[1]) if len(tok.tag) == 2 and tok.tag[1].isdigit() else 1
            heading_text = ""
            if idx + 1 < n and tokens[idx + 1].type == "inline":
                heading_text = tokens[idx + 1].content.strip()
            while idx < n and tokens[idx].type != "heading_close":
                idx += 1

            if heading_text:
                starts_chapter = level <= chapter_heading_level and (
                    not use_explicit_chapters or bool(_CHAPTER_MARKER_RE.match(heading_text))
                )
                if starts_chapter:
                    if seen_chapter_heading or seen_any_content:
                        chapter_index += 1
                    chapter_title = heading_text
                    seen_chapter_heading = True
                elif (
                    use_explicit_chapters
                    and blocks
                    and blocks[-1].kind == "heading"
                    and _CHAPTER_MARKER_RE.match(blocks[-1].raw_text)
                    and blocks[-1].chapter_index == chapter_index
                ):
                    chapter_title = f"{blocks[-1].raw_text}: {heading_text}"
                    blocks[-1].chapter_title = chapter_title
                blocks.append(
                    _RawBlock(
                        kind="heading",
                        raw_text=heading_text,
                        chapter_index=chapter_index,
                        chapter_title=chapter_title,
                    )
                )
                seen_any_content = True
            idx += 1
            continue

        if tok.type in ("fence", "code_block"):
            code_text = tok.content.rstrip("\n")
            if code_text.strip():
                lang = tok.info.strip().split()[0] if tok.info and tok.info.strip() else None
                blocks.append(
                    _RawBlock(
                        kind="code",
                        raw_text=code_text,
                        chapter_index=chapter_index,
                        chapter_title=chapter_title,
                        language=lang,
                    )
                )
                seen_any_content = True
            idx += 1
            continue

        if tok.type == "table_open":
            table_md, end_idx = _render_table_markdown(tokens, idx)
            if table_md.strip():
                blocks.append(
                    _RawBlock(
                        kind="table",
                        raw_text=table_md,
                        chapter_index=chapter_index,
                        chapter_title=chapter_title,
                    )
                )
                seen_any_content = True
            idx = end_idx + 1
            continue

        if tok.type == "paragraph_open":
            para_text = ""
            if idx + 1 < n and tokens[idx + 1].type == "inline":
                para_text = tokens[idx + 1].content.strip()
            while idx < n and tokens[idx].type != "paragraph_close":
                idx += 1

            if para_text:
                fig_match = _FIGURE_MD_RE.match(para_text)
                if fig_match:
                    alt = fig_match.group("alt").strip() or "Technical diagram"
                    img_path = fig_match.group("path").strip()
                    blocks.append(
                        _RawBlock(
                            kind="figure",
                            raw_text=alt,
                            chapter_index=chapter_index,
                            chapter_title=chapter_title,
                            image_path=img_path,
                        )
                    )
                else:
                    blocks.append(
                        _RawBlock(
                            kind="prose",
                            raw_text=para_text,
                            chapter_index=chapter_index,
                            chapter_title=chapter_title,
                        )
                    )
                seen_any_content = True
            idx += 1
            continue

        idx += 1

    return blocks


_MAIN_START_RE = re.compile(
    r"^(?:chapter\s+(?:1|one)\b|1[\.:\s]+\S|introduction\b|part\s+(?:1|i)\b)",
    re.IGNORECASE,
)
_FRONT_NOISE_RE = re.compile(
    r"\b(?:copyright|isbn|all rights reserved|table of contents|contents|dedication|"
    r"praise for|foreword|preface|acknowledgments?|published by|library of congress|"
    r"trademarks?)\b",
    re.IGNORECASE,
)
_BACK_MATTER_RE = re.compile(
    r"^(?:(?:appendix\s+[a-z0-9]+|a\d+)[\.:\s-]+)?"
    r"(?:bibliography|references|index$|glossary|colophon|about the authors?|"
    r"possible answers(?:\s+to.*)?|answers to (?:the )?exercises|"
    r"summary of (?:design principles|red flags))\b",
    re.IGNORECASE,
)


def _apply_matter_handling(blocks: list[_RawBlock], config: ChunkerConfig) -> list[_RawBlock]:
    """Collapse or skip front matter and back matter blocks based on config."""
    if not blocks:
        return blocks

    result = list(blocks)

    # 1. Back-matter detection (scan headings in the second half of the book)
    if config.back_matter_mode != "keep" and len(result) >= 6:
        back_start: Optional[int] = None
        min_idx = len(result) // 2
        for i in range(min_idx, len(result)):
            blk = result[i]
            if blk.kind == "heading" and _BACK_MATTER_RE.match(blk.raw_text.strip()):
                # Include an immediately preceding "Appendix 1" / "Appendix A" banner heading
                if (
                    i > 0
                    and result[i - 1].kind == "heading"
                    and re.match(r"^appendix\s+[a-z0-9]+\s*$", result[i - 1].raw_text.strip(), re.IGNORECASE)
                ):
                    back_start = i - 1
                else:
                    back_start = i
                break

        if back_start is not None:
            back_blocks = result[back_start:]
            result = result[:back_start]
            if config.back_matter_mode == "outro":
                back_text = "\n\n".join(b.raw_text for b in back_blocks)[: config.max_matter_chars]
                last_ch = result[-1].chapter_index + 1 if result else 0
                result.append(
                    _RawBlock(
                        kind="back_matter",
                        raw_text=back_text,
                        chapter_index=last_ch,
                        chapter_title="Closing Note",
                    )
                )

    # 2. Front-matter detection (scan headings in the first 45% of the book, or first 12 blocks)
    if config.front_matter_mode != "keep" and len(result) >= 4:
        max_scan = max(12, int(len(result) * 0.45))
        main_start: Optional[int] = None
        for i in range(1, min(len(result), max_scan)):
            blk = result[i]
            if blk.kind == "heading" and _MAIN_START_RE.match(blk.raw_text.strip()):
                front_sample = "\n".join(b.raw_text for b in result[:i])[:4000]
                if i >= 3 or _FRONT_NOISE_RE.search(front_sample):
                    main_start = i
                    break

        if main_start is not None:
            front_blocks = result[:main_start]
            body_blocks = result[main_start:]
            new_blocks: list[_RawBlock] = []
            if config.front_matter_mode == "synopsis":
                front_text = "\n\n".join(b.raw_text for b in front_blocks)[: config.max_matter_chars]
                new_blocks.append(
                    _RawBlock(
                        kind="front_matter",
                        raw_text=front_text,
                        chapter_index=0,
                        chapter_title="Book Overview",
                    )
                )

            offset = 1 if new_blocks else 0
            old_to_new: dict[int, int] = {}
            next_ch = offset
            for blk in body_blocks:
                if blk.chapter_index not in old_to_new:
                    old_to_new[blk.chapter_index] = next_ch
                    next_ch += 1
                new_blocks.append(
                    _RawBlock(
                        kind=blk.kind,
                        raw_text=blk.raw_text,
                        chapter_index=old_to_new[blk.chapter_index],
                        chapter_title=blk.chapter_title,
                        language=blk.language,
                        image_path=blk.image_path,
                    )
                )
            result = new_blocks

    return result


def chunk_markdown(
    markdown: str,
    *,
    book_slug: str,
    config: ChunkerConfig,
    title: Optional[str] = None,
    author: str = "Unknown Author",
    source_pdf: Optional[str] = None,
) -> BookManifest:
    """Convert Markdown text into a BookManifest with typed chunks and context windows."""
    raw_blocks = _extract_raw_blocks(markdown, chapter_heading_level=config.chapter_heading_level)
    raw_blocks = _apply_matter_handling(raw_blocks, config)

    chunks: list[Chunk] = []
    seq = 0

    for idx, block in enumerate(raw_blocks):
        if block.kind == "heading":
            seq += 1
            spoken = normalize_for_speech(block.raw_text, config.custom_replacements)
            chunks.append(
                Chunk(
                    chunk_id=f"ch{block.chapter_index:02d}_{seq:04d}",
                    chapter_index=block.chapter_index,
                    chapter_title=block.chapter_title,
                    kind="heading",
                    raw_text=block.raw_text,
                    spoken_text=spoken,
                    content_hash=compute_content_hash(kind="heading", raw_text=block.raw_text),
                )
            )
            continue

        if block.kind == "prose":
            normalized = normalize_for_speech(block.raw_text, config.custom_replacements)
            segments = split_prose_sentences(
                normalized,
                min_chars=config.min_prose_chars,
                max_chars=config.max_prose_chars,
            )
            for segment in segments:
                seq += 1
                chunks.append(
                    Chunk(
                        chunk_id=f"ch{block.chapter_index:02d}_{seq:04d}",
                        chapter_index=block.chapter_index,
                        chapter_title=block.chapter_title,
                        kind="prose",
                        raw_text=segment,
                        spoken_text=segment,
                        content_hash=compute_content_hash(kind="prose", raw_text=segment),
                    )
                )
            continue

        if block.kind in ("front_matter", "back_matter"):
            seq += 1
            chunks.append(
                Chunk(
                    chunk_id=f"ch{block.chapter_index:02d}_{seq:04d}",
                    chapter_index=block.chapter_index,
                    chapter_title=block.chapter_title,
                    kind=block.kind,
                    raw_text=block.raw_text,
                    spoken_text=None,
                    content_hash=compute_content_hash(kind=block.kind, raw_text=block.raw_text),
                )
            )
            continue

        before_paras: list[str] = []
        if config.context_before_paragraphs > 0:
            for prev_idx in range(idx - 1, -1, -1):
                prev = raw_blocks[prev_idx]
                if prev.chapter_index != block.chapter_index:
                    break
                if prev.kind == "prose":
                    before_paras.append(prev.raw_text)
                    if len(before_paras) >= config.context_before_paragraphs:
                        break
            before_paras.reverse()

        after_paras: list[str] = []
        if config.context_after_paragraphs > 0:
            for next_idx in range(idx + 1, len(raw_blocks)):
                nxt = raw_blocks[next_idx]
                if nxt.chapter_index != block.chapter_index:
                    break
                if nxt.kind == "prose":
                    after_paras.append(nxt.raw_text)
                    if len(after_paras) >= config.context_after_paragraphs:
                        break

        context_before = "\n\n".join(before_paras) if before_paras else None
        context_after = "\n\n".join(after_paras) if after_paras else None

        seq += 1
        chunks.append(
            Chunk(
                chunk_id=f"ch{block.chapter_index:02d}_{seq:04d}",
                chapter_index=block.chapter_index,
                chapter_title=block.chapter_title,
                kind=block.kind,
                language=block.language,
                raw_text=block.raw_text,
                image_path=block.image_path,
                context_before=context_before,
                context_after=context_after,
                spoken_text=None,
                content_hash=compute_content_hash(
                    kind=block.kind,
                    raw_text=block.raw_text,
                    language=block.language,
                    context_before=context_before,
                    context_after=context_after,
                    image_path=block.image_path,
                ),
            )
        )

    book_title = title or title_from_slug(book_slug)
    return BookManifest(
        book_slug=book_slug,
        title=book_title,
        author=author,
        source_pdf=source_pdf,
        chunks=chunks,
    )


def run_chunker(
    workspace: WorkspacePaths,
    config: ChunkerConfig,
    *,
    title: Optional[str] = None,
    author: str = "Unknown Author",
    source_pdf: Optional[str] = None,
) -> BookManifest:
    """Read `01_parsed.md`, build chunks, and write `02_chunks.json`."""
    if not workspace.parsed_md.exists():
        raise FileNotFoundError(
            f"Parsed Markdown not found at {workspace.parsed_md}. Run Stage 1 (`parse`) first."
        )

    markdown = workspace.parsed_md.read_text(encoding="utf-8")
    manifest = chunk_markdown(
        markdown,
        book_slug=workspace.book_slug,
        config=config,
        title=title,
        author=author,
        source_pdf=source_pdf,
    )
    save_manifest(manifest, workspace.chunks_json)
    logger.info(
        "Chunked %s into %d chunks (%s)",
        workspace.parsed_md,
        len(manifest.chunks),
        manifest.counts_by_kind(),
    )
    return manifest
