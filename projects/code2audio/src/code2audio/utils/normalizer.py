"""Text normalization for technical prose prior to TTS synthesis.

Expands inline programming symbols, Big-O notation, technical acronyms, and
Markdown formatting into natural spoken English while preserving sentence flow.
"""

from __future__ import annotations

import re
from typing import Iterable, Tuple

from code2audio.config import RegexReplacement

# Ordered regex rules applied to prose/heading text.
_BIG_O_RULES: list[Tuple[re.Pattern[str], str]] = [
    (re.compile(r"\bO\(\s*n\s*log\s*n\s*\)", re.IGNORECASE), "big O of n log n"),
    (re.compile(r"\bO\(\s*log\s*n\s*\)", re.IGNORECASE), "big O of log n"),
    (re.compile(r"\bO\(\s*n\^2\s*\)", re.IGNORECASE), "big O of n squared"),
    (re.compile(r"\bO\(\s*n²\s*\)", re.IGNORECASE), "big O of n squared"),
    (re.compile(r"\bO\(\s*n\^3\s*\)", re.IGNORECASE), "big O of n cubed"),
    (re.compile(r"\bO\(\s*n³\s*\)", re.IGNORECASE), "big O of n cubed"),
    (re.compile(r"\bO\(\s*2\^n\s*\)", re.IGNORECASE), "big O of 2 to the n"),
    (re.compile(r"\bO\(\s*n!\s*\)", re.IGNORECASE), "big O of n factorial"),
    (re.compile(r"\bO\(\s*1\s*\)"), "big O of 1"),
    (re.compile(r"\bO\(\s*n\s*\)"), "big O of n"),
    (re.compile(r"\bO\(\s*([A-Za-z0-9_+\-\s*]+)\s*\)"), r"big O of \1"),
]

_TECH_TERM_RULES: list[Tuple[re.Pattern[str], str]] = [
    (re.compile(r"\bC\+\+(?!\w)"), "C plus plus"),
    (re.compile(r"\bC#(?!\w)"), "C sharp"),
    (re.compile(r"\bF#(?!\w)"), "F sharp"),
    (re.compile(r"(?<!\w)\.NET\b"), "dot net"),
    (re.compile(r"\bNode\.js\b", re.IGNORECASE), "Node J S"),
    (re.compile(r"\bNext\.js\b", re.IGNORECASE), "Next J S"),
    (re.compile(r"\bVue\.js\b", re.IGNORECASE), "Vue J S"),
    (re.compile(r"\bReact\.js\b", re.IGNORECASE), "React J S"),
    (re.compile(r"\bTCP/IP\b"), "T C P I P"),
    (re.compile(r"\bCI/CD\b"), "C I C D"),
    (re.compile(r"\bUI/UX\b"), "U I U X"),
    (re.compile(r"\bI/O\b"), "I O"),
    (re.compile(r"\bHTTP/2\b"), "H T T P 2"),
    (re.compile(r"\bHTTP/3\b"), "H T T P 3"),
    (re.compile(r"\bUTF-8\b"), "U T F 8"),
    (re.compile(r"\bUTF-16\b"), "U T F 16"),
    (re.compile(r"\bgRPC\b"), "G R P C"),
    (re.compile(r"\basync/await\b", re.IGNORECASE), "async await"),
    (re.compile(r"\bread/write\b", re.IGNORECASE), "read or write"),
]

_OPERATOR_RULES: list[Tuple[re.Pattern[str], str]] = [
    (re.compile(r"(?<!=)===(?!=)"), " strictly equals "),
    (re.compile(r"!=="), " strictly not equal to "),
    (re.compile(r"(?<!=)==(?!=)"), " equals "),
    (re.compile(r"!="), " not equal to "),
    (re.compile(r"<="), " less than or equal to "),
    (re.compile(r">="), " greater than or equal to "),
    (re.compile(r"->"), " returns "),
    (re.compile(r"=>"), " maps to "),
    (re.compile(r"::"), " double colon "),
    (re.compile(r"&&"), " logical and "),
    (re.compile(r"\|\|"), " logical or "),
    (re.compile(r"\?\?"), " nullish coalescing "),
    (re.compile(r"\+="), " plus equals "),
    (re.compile(r"-="), " minus equals "),
    (re.compile(r"\*="), " times equals "),
    (re.compile(r"/="), " divided by equals "),
    (re.compile(r"<<"), " left shift "),
    (re.compile(r">>"), " right shift "),
]

_MD_IMAGE_RE = re.compile(r"!\[([^\]]*)\]\([^)]+\)")
_MD_LINK_RE = re.compile(r"\[([^\]]+)\]\([^)]+\)")
_INLINE_CODE_RE = re.compile(r"`([^`]+)`")
_BOLD_ITALIC_RE = re.compile(r"\*\*\*([^*]+)\*\*\*")
_BOLD_RE = re.compile(r"\*\*([^*]+)\*\*")
_ITALIC_STAR_RE = re.compile(r"(?<!\*)\*([^*]+)\*(?!\*)")
_BOLD_UNDER_RE = re.compile(r"(?<!\w)__([^_]+)__(?!\w)")
_ITALIC_UNDER_RE = re.compile(r"(?<!\w)_([^_]+)_(?!\w)")
_HTML_TAG_RE = re.compile(r"</?[a-zA-Z][^>]*>")
_WHITESPACE_RE = re.compile(r"\s+")
_SPACE_BEFORE_PUNCT_RE = re.compile(r"\s+([,.;:!?])")


def _clean_inline_code(match: re.Match[str]) -> str:
    """Convert inline backtick code spans into cleaner spoken text."""
    token = match.group(1).strip()
    if not token:
        return ""
    # Strip trailing empty call parentheses like `foo()` -> `foo`
    if token.endswith("()"):
        token = token[:-2]
    # Replace underscores in snake_case identifiers with spaces for cleaner TTS
    if re.fullmatch(r"[A-Za-z0-9_]+", token) and "_" in token:
        token = token.replace("_", " ").strip()
    return token


def normalize_for_speech(
    text: str,
    custom_replacements: Iterable[RegexReplacement] = (),
) -> str:
    """Normalize technical Markdown prose for clear TTS pronunciation."""
    if not text:
        return ""

    result = text

    # 1. Strip Markdown links, images, and inline HTML tags
    result = _MD_IMAGE_RE.sub(lambda m: m.group(1).strip(), result)
    result = _MD_LINK_RE.sub(lambda m: m.group(1), result)
    result = _HTML_TAG_RE.sub(" ", result)

    # 2. Unwrap inline code spans before operator expansion so `a != b` is expanded
    result = _INLINE_CODE_RE.sub(_clean_inline_code, result)

    # 3. Strip Markdown emphasis markers while avoiding snake_case mangling
    result = _BOLD_ITALIC_RE.sub(r"\1", result)
    result = _BOLD_RE.sub(r"\1", result)
    result = _ITALIC_STAR_RE.sub(r"\1", result)
    result = _BOLD_UNDER_RE.sub(r"\1", result)
    result = _ITALIC_UNDER_RE.sub(r"\1", result)

    # 4. Expand Big-O notation, technical terms, and multi-char operators
    for pattern, repl in _BIG_O_RULES:
        result = pattern.sub(repl, result)

    for pattern, repl in _TECH_TERM_RULES:
        result = pattern.sub(repl, result)

    for pattern, repl in _OPERATOR_RULES:
        result = pattern.sub(repl, result)

    # 5. Apply user-supplied custom regex replacements
    for rule in custom_replacements:
        result = re.sub(rule.pattern, rule.replacement, result)

    # 6. Tidy whitespace and punctuation spacing
    result = _WHITESPACE_RE.sub(" ", result).strip()
    result = _SPACE_BEFORE_PUNCT_RE.sub(r"\1", result)
    return result


def sanitize_llm_narration(text: str) -> str:
    """Safety net that strips accidental Markdown/backticks from LLM narration output."""
    cleaned = text.strip()
    # Remove fenced code blocks if the LLM accidentally emitted one
    cleaned = re.sub(r"```[a-zA-Z0-9_-]*\n?", "", cleaned)
    cleaned = cleaned.replace("```", "")
    # Remove leading bullet/list markers at line starts
    cleaned = re.sub(r"(?m)^\s*(?:[-*+]\s+|\d+[.)]\s+)", "", cleaned)
    # Remove heading hashes
    cleaned = re.sub(r"(?m)^#{1,6}\s+", "", cleaned)
    # Strip backticks and bold/italic markers
    cleaned = _INLINE_CODE_RE.sub(r"\1", cleaned)
    cleaned = _BOLD_ITALIC_RE.sub(r"\1", cleaned)
    cleaned = _BOLD_RE.sub(r"\1", cleaned)
    cleaned = _ITALIC_STAR_RE.sub(r"\1", cleaned)
    cleaned = _WHITESPACE_RE.sub(" ", cleaned).strip()
    cleaned = _SPACE_BEFORE_PUNCT_RE.sub(r"\1", cleaned)
    return cleaned
