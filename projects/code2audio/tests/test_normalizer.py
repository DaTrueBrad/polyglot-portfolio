"""Tests for technical prose normalization and LLM output sanitization."""

from code2audio.config import RegexReplacement
from code2audio.utils.normalizer import normalize_for_speech, sanitize_llm_narration


def test_big_o_and_operators() -> None:
    text = "Merge sort runs in O(n log n) time when `left != right` and `fn(x) -> bool`."
    out = normalize_for_speech(text)
    assert "big O of n log n" in out
    assert "not equal to" in out
    assert "returns" in out
    assert "`" not in out


def test_tech_terms_and_markdown_stripping() -> None:
    text = "In **C++** and *Node.js*, see [the docs](https://example.com) for `my_helper_fn()` I/O."
    out = normalize_for_speech(text)
    assert "C plus plus" in out
    assert "Node J S" in out
    assert "the docs" in out
    assert "https://example.com" not in out
    assert "my helper fn" in out
    assert "I O" in out


def test_custom_replacements() -> None:
    rules = [RegexReplacement(pattern=r"\bk8s\b", replacement="Kubernetes")]
    assert normalize_for_speech("Deploy on k8s.", rules) == "Deploy on Kubernetes."


def test_sanitize_llm_narration_strips_markdown() -> None:
    raw = "## Explanation\n- Uses `HashMap` to cache **results**.\n```rust\nlet x = 1;\n```"
    cleaned = sanitize_llm_narration(raw)
    assert "#" not in cleaned
    assert "`" not in cleaned
    assert "**" not in cleaned
    assert not cleaned.startswith("-")
