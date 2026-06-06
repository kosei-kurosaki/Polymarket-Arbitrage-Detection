"""Market title normalization for embedding and comparison."""

from __future__ import annotations

import re


_NOISE = re.compile(r"\b(will|the|a|an|in|on|at|by|for|of|to|be|is|are|was|were)\b", re.I)
_WHITESPACE = re.compile(r"\s+")
_PUNCT = re.compile(r"[^\w\s]")


def normalize(title: str) -> str:
    """Lowercase, strip punctuation and stopwords, collapse whitespace."""
    text = title.lower()
    text = _PUNCT.sub(" ", text)
    text = _NOISE.sub(" ", text)
    text = _WHITESPACE.sub(" ", text).strip()
    return text


def tokenize(title: str) -> set[str]:
    """Return set of tokens from a normalized title."""
    return set(normalize(title).split())


def jaccard_similarity(a: str, b: str) -> float:
    """Token-level Jaccard similarity between two titles."""
    ta, tb = tokenize(a), tokenize(b)
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / len(ta | tb)
