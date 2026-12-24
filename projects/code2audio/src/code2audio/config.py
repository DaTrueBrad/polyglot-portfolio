"""Pydantic configuration loader for Code2Audio."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Literal, Optional

import yaml
from pydantic import BaseModel, Field

SignpostMode = Literal["voice", "chimes", "both", "none"]
FrontMatterMode = Literal["synopsis", "skip", "keep"]
BackMatterMode = Literal["outro", "skip", "keep"]

DEFAULT_CODE_SYSTEM_PROMPT = (
    "You are narrating a software engineering audiobook. Your job is to explain a code block "
    "to a listener who cannot see the screen.\n\n"
    "Rules:\n"
    "- Write strictly for the ear: use natural, conversational prose.\n"
    "- NEVER use Markdown, bullet points, numbered lists, or backticks.\n"
    "- NEVER read raw syntax, punctuation, or boilerplate line-by-line.\n"
    "- Use the surrounding context to explain WHY the author included this code and WHAT key "
    "concept or pattern it demonstrates.\n"
    "- Vary your opening transitions naturally (avoid repeating the same stock phrase).\n"
    "- Keep short snippets (under 15 lines) to 2-3 punchy sentences; keep larger algorithms or "
    "classes to one concise paragraph."
)

DEFAULT_TABLE_SYSTEM_PROMPT = (
    "You are narrating a software engineering audiobook. Your job is to summarize a Markdown "
    "table to a listener who cannot see the screen.\n\n"
    "Rules:\n"
    "- Write strictly for the ear: use natural, conversational prose.\n"
    "- NEVER use Markdown, pipes, bullet points, numbered lists, or backticks.\n"
    "- Never read cell-by-cell grid coordinates; instead highlight the structure, key comparisons, "
    "trade-offs, and notable outliers.\n"
    '- Start with a brief, natural transition (e.g., "The table here compares...").\n'
    "- Keep the summary concise and clear—typically 2 to 5 sentences depending on table size."
)

DEFAULT_FIGURE_SYSTEM_PROMPT = (
    "You are narrating a software engineering audiobook. Your job is to describe a technical "
    "diagram or architecture figure to a listener who cannot see the screen.\n\n"
    "Rules:\n"
    "- Write strictly for the ear: use natural, conversational prose.\n"
    "- NEVER use Markdown, bullet points, numbered lists, or backticks.\n"
    "- Explain the components, data flow, and relationships shown in the diagram, tying them "
    "back to the surrounding text.\n"
    '- Start with a brief, natural transition (e.g., "The diagram illustrates...").\n'
    "- Keep the explanation to one concise paragraph."
)

DEFAULT_FRONT_MATTER_SYSTEM_PROMPT = (
    "You are opening a software engineering audiobook. Below is the book's front matter "
    "(title page, copyright, praise, table of contents, foreword, or preface).\n\n"
    "Rules:\n"
    "- Write a crisp, engaging 30-to-60 second spoken overview (roughly 4 to 6 sentences) that "
    "introduces the book's title, author(s), core premise, and major themes.\n"
    "- Completely ignore copyright notices, ISBNs, publisher addresses, legal boilerplate, "
    "trademark lists, and page numbers.\n"
    "- End with a brief, natural transition into the start of the book.\n"
    "- Write strictly for the ear: NEVER use Markdown, bullet points, numbered lists, or backticks."
)

DEFAULT_BACK_MATTER_SYSTEM_PROMPT = (
    "You are closing a software engineering audiobook. Below is an excerpt of the book's "
    "back matter (bibliography, index, glossary, or exercise answers).\n\n"
    "Rules:\n"
    "- Write a brief, warm 1-to-2 sentence spoken outro noting that the main chapters have "
    "concluded and mentioning what reference material is included in the print edition.\n"
    "- NEVER read bibliography entries, index terms, or exercise answers.\n"
    "- Write strictly for the ear: NEVER use Markdown, bullet points, or lists."
)


class RegexReplacement(BaseModel):
    """Custom regex substitution rule for text normalization."""

    pattern: str
    replacement: str


class ParserConfig(BaseModel):
    extract_figures: bool = False
    images_scale: float = 2.0
    merge_adjacent_code_blocks: bool = True
    do_ocr: bool = True


class ChunkerConfig(BaseModel):
    chapter_heading_level: int = Field(default=1, ge=1, le=6)
    min_prose_chars: int = Field(default=400, ge=50)
    max_prose_chars: int = Field(default=600, ge=100)
    context_before_paragraphs: int = Field(default=2, ge=0)
    context_after_paragraphs: int = Field(default=1, ge=0)
    front_matter_mode: FrontMatterMode = "synopsis"
    back_matter_mode: BackMatterMode = "outro"
    max_matter_chars: int = Field(default=6000, ge=500)
    custom_replacements: list[RegexReplacement] = Field(default_factory=list)


class NarratorConfig(BaseModel):
    gemini_api_base_url: str = "https://generativelanguage.googleapis.com/v1beta"
    api_key: Optional[str] = None
    model: str = "gemini-2.5-flash"
    vision_model: Optional[str] = None
    temperature: float = Field(default=0.3, ge=0.0, le=2.0)
    timeout_seconds: float = Field(default=120.0, gt=0.0)
    max_retries: int = Field(default=4, ge=1)
    checkpoint_interval: int = Field(default=5, ge=1)
    code_system_prompt: str = DEFAULT_CODE_SYSTEM_PROMPT
    table_system_prompt: str = DEFAULT_TABLE_SYSTEM_PROMPT
    figure_system_prompt: str = DEFAULT_FIGURE_SYSTEM_PROMPT
    front_matter_system_prompt: str = DEFAULT_FRONT_MATTER_SYSTEM_PROMPT
    back_matter_system_prompt: str = DEFAULT_BACK_MATTER_SYSTEM_PROMPT

    def resolve_api_key(self) -> str:
        """Resolve the Gemini API key from config or environment variables."""
        key = (
            self.api_key
            or os.environ.get("GEMINI_API_KEY")
            or os.environ.get("GOOGLE_API_KEY")
            or ""
        ).strip()
        if not key:
            raise RuntimeError(
                "Gemini API key not found. Set GEMINI_API_KEY (or GOOGLE_API_KEY) "
                "or pass api_key in NarratorConfig."
            )
        return key


class SynthesizerConfig(BaseModel):
    lang_code: str = "a"
    voice: str = "af_heart"
    code_voice: str = "am_adam"
    speed: float = Field(default=1.0, gt=0.25, lt=3.0)
    sample_rate: int = 24000
    signpost_mode: SignpostMode = "both"
    code_start_chime: str = "assets/code_start.wav"
    code_end_chime: str = "assets/code_end.wav"
    chime_padding_ms: int = Field(default=250, ge=0)
    device: Optional[str] = None
    batch_prose_chars: int = Field(default=0, ge=0)


class PackagerConfig(BaseModel):
    paragraph_gap_ms: int = Field(default=400, ge=0)
    chapter_gap_ms: int = Field(default=1200, ge=0)
    bitrate: str = "64k"
    sample_rate: int = 24000
    channels: int = 1
    author: str = "Unknown Author"
    genre: str = "Audiobook"


class AppConfig(BaseModel):
    workspace_root: str = "./workspace"
    parser: ParserConfig = Field(default_factory=ParserConfig)
    chunker: ChunkerConfig = Field(default_factory=ChunkerConfig)
    narrator: NarratorConfig = Field(default_factory=NarratorConfig)
    synthesizer: SynthesizerConfig = Field(default_factory=SynthesizerConfig)
    packager: PackagerConfig = Field(default_factory=PackagerConfig)


def find_project_root() -> Path:
    """Locate the repository root containing config.yaml or pyproject.toml."""
    cwd = Path.cwd()
    if (cwd / "config.yaml").exists() or (cwd / "pyproject.toml").exists():
        return cwd
    module_root = Path(__file__).resolve().parent.parent.parent
    if (module_root / "config.yaml").exists() or (module_root / "pyproject.toml").exists():
        return module_root
    return cwd


def resolve_asset_path(raw_path: str) -> Path:
    """Resolve an asset path relative to CWD first, then repository root."""
    candidate = Path(raw_path)
    if candidate.is_absolute() or candidate.exists():
        return candidate
    repo_candidate = find_project_root() / raw_path
    if repo_candidate.exists():
        return repo_candidate
    return candidate


def load_config(config_path: Optional[Path] = None) -> AppConfig:
    """Load AppConfig from YAML file if present, otherwise return defaults."""
    if config_path is not None:
        path = Path(config_path)
        if not path.exists():
            raise FileNotFoundError(f"Config file not found: {path}")
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        return AppConfig.model_validate(data)

    for candidate in (Path.cwd() / "config.yaml", find_project_root() / "config.yaml"):
        if candidate.exists():
            data = yaml.safe_load(candidate.read_text(encoding="utf-8")) or {}
            return AppConfig.model_validate(data)

    return AppConfig()
