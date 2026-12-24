"""Stage 1: Layout-aware PDF parsing via Docling -> clean Markdown."""

from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import Any, Callable, Optional

from code2audio.config import ParserConfig
from code2audio.utils.workspace import WorkspacePaths, write_text_atomic

logger = logging.getLogger(__name__)

# Matches a fenced code block (```lang\n...\n```)
_FENCED_BLOCK_RE = re.compile(
    r"(?P<open>^```(?P<lang>[A-Za-z0-9_+#.-]*)[ \t]*\n)(?P<body>.*?)(?P<close>^```[ \t]*$)",
    re.MULTILINE | re.DOTALL,
)

# Separators allowed between two code blocks split across a PDF page boundary
_PAGE_BREAK_SEPARATOR_RE = re.compile(
    r"^(?:\s|\f|<!--\s*page[- ]?break\s*-->|-{3,}|\*{3,})*$",
    re.IGNORECASE,
)

_IMAGE_PLACEHOLDER_RE = re.compile(r"<!--\s*image\s*-->")


def merge_adjacent_code_blocks(markdown: str) -> str:
    """Merge consecutive fenced code blocks separated only by blank lines or page breaks.

    Preserves multi-page code listings as a single coherent code block.
    """
    matches = list(_FENCED_BLOCK_RE.finditer(markdown))
    if len(matches) < 2:
        return markdown

    pieces: list[str] = []
    cursor = 0
    idx = 0

    while idx < len(matches):
        current = matches[idx]
        pieces.append(markdown[cursor : current.start()])

        merged_lang = current.group("lang").strip()
        merged_body = current.group("body")
        end_pos = current.end()

        while idx + 1 < len(matches):
            nxt = matches[idx + 1]
            between = markdown[end_pos : nxt.start()]
            nxt_lang = nxt.group("lang").strip()

            languages_compatible = (
                not merged_lang
                or not nxt_lang
                or merged_lang.lower() == nxt_lang.lower()
            )
            if languages_compatible and _PAGE_BREAK_SEPARATOR_RE.match(between):
                if not merged_lang and nxt_lang:
                    merged_lang = nxt_lang
                if merged_body and not merged_body.endswith("\n"):
                    merged_body += "\n"
                merged_body += nxt.group("body")
                end_pos = nxt.end()
                idx += 1
            else:
                break

        pieces.append(f"```{merged_lang}\n{merged_body}```")
        cursor = end_pos
        idx += 1

    pieces.append(markdown[cursor:])
    return "".join(pieces)


def _extract_figures_from_doc(doc: Any, workspace: WorkspacePaths) -> list[str]:
    """Save picture items from a Docling document into workspace/01_figures/."""
    saved_paths: list[str] = []
    if not hasattr(doc, "iterate_items"):
        return saved_paths

    workspace.figures_dir.mkdir(parents=True, exist_ok=True)
    fig_idx = 0

    for item, _level in doc.iterate_items():
        label = getattr(item, "label", None)
        label_str = str(label.value if hasattr(label, "value") else label).lower()
        if label_str != "picture":
            continue
        get_image = getattr(item, "get_image", None)
        if not callable(get_image):
            continue
        image = get_image(doc)
        if image is None:
            continue

        fig_idx += 1
        rel_path = f"01_figures/fig_{fig_idx:04d}.png"
        out_path = workspace.root / rel_path
        image.save(str(out_path), format="PNG")
        saved_paths.append(rel_path)

    return saved_paths


def _inject_figure_links(markdown: str, figure_rel_paths: list[str]) -> str:
    """Replace Docling `<!-- image -->` placeholders with Markdown image links."""
    if not figure_rel_paths:
        return markdown

    it = iter(enumerate(figure_rel_paths, start=1))

    def _replace(_match: re.Match[str]) -> str:
        try:
            idx, rel_path = next(it)
            return f"\n\n![Figure {idx}]({rel_path})\n\n"
        except StopIteration:
            return ""

    return _IMAGE_PLACEHOLDER_RE.sub(_replace, markdown)


def _build_default_converter(config: ParserConfig) -> Any:
    """Instantiate Docling DocumentConverter lazily."""
    try:
        from docling.datamodel.base_models import InputFormat
        from docling.datamodel.pipeline_options import PdfPipelineOptions
        from docling.document_converter import DocumentConverter, PdfFormatOption
    except ImportError as exc:
        raise RuntimeError(
            "Docling is not installed. Run `uv sync` on your target machine to install it."
        ) from exc

    pipeline_options = PdfPipelineOptions()
    pipeline_options.do_ocr = config.do_ocr
    pipeline_options.generate_picture_images = config.extract_figures
    if config.extract_figures:
        pipeline_options.images_scale = config.images_scale

    return DocumentConverter(
        format_options={
            InputFormat.PDF: PdfFormatOption(pipeline_options=pipeline_options),
        }
    )


def parse_pdf(
    pdf_path: Path,
    workspace: WorkspacePaths,
    config: ParserConfig,
    *,
    force: bool = False,
    converter_factory: Optional[Callable[[ParserConfig], Any]] = None,
) -> Path:
    """Convert a PDF into layout-aware Markdown at `workspace/01_parsed.md`."""
    pdf_path = Path(pdf_path).resolve()
    if not pdf_path.exists():
        raise FileNotFoundError(f"PDF file not found: {pdf_path}")

    workspace.ensure_dirs()
    if workspace.parsed_md.exists() and not force:
        logger.info("Using cached parsed Markdown at %s", workspace.parsed_md)
        return workspace.parsed_md

    factory = converter_factory or _build_default_converter
    converter = factory(config)
    result = converter.convert(str(pdf_path))
    doc = result.document
    markdown = doc.export_to_markdown()

    if config.extract_figures:
        figures = _extract_figures_from_doc(doc, workspace)
        markdown = _inject_figure_links(markdown, figures)
        logger.info("Extracted %d figure image(s) to %s", len(figures), workspace.figures_dir)

    if config.merge_adjacent_code_blocks:
        markdown = merge_adjacent_code_blocks(markdown)

    markdown = markdown.strip() + "\n"
    write_text_atomic(workspace.parsed_md, markdown)
    logger.info("Wrote parsed Markdown (%d chars) to %s", len(markdown), workspace.parsed_md)
    return workspace.parsed_md
