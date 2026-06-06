"""Phase 2 unit tests — semantics."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from polymarket_arb.semantics.normalizer import jaccard_similarity, normalize, tokenize
from polymarket_arb.semantics.embedder import Embedder, cosine_similarity
from polymarket_arb.storage.models import Market

import numpy as np

FIXTURE_PATH = Path(__file__).parent.parent / "fixtures" / "markets.json"


@pytest.fixture
def sample_markets() -> list[Market]:
    data = json.loads(FIXTURE_PATH.read_text())
    return [Market(**m) for m in data["markets"]]


# ── normalizer ────────────────────────────────────────────────────────────────

def test_normalize_removes_stopwords() -> None:
    result = normalize("Will the Fed cut rates in Q1 2025?")
    assert "will" not in result
    assert "the" not in result
    assert "fed" in result


def test_jaccard_identical() -> None:
    assert jaccard_similarity("foo bar", "foo bar") == pytest.approx(1.0)


def test_jaccard_disjoint() -> None:
    assert jaccard_similarity("apple orange", "banana grape") == pytest.approx(0.0)


def test_jaccard_partial() -> None:
    sim = jaccard_similarity("candidate a wins election", "candidate b wins election")
    assert 0 < sim < 1


# ── embedder ──────────────────────────────────────────────────────────────────

def test_cosine_similarity_identical() -> None:
    v = np.array([1.0, 2.0, 3.0])
    assert cosine_similarity(v, v) == pytest.approx(1.0)


def test_cosine_similarity_orthogonal() -> None:
    a = np.array([1.0, 0.0])
    b = np.array([0.0, 1.0])
    assert cosine_similarity(a, b) == pytest.approx(0.0)


def test_embed_markets_shape(sample_markets: list[Market]) -> None:
    embedder = Embedder()
    matrix = embedder.embed_markets(sample_markets)
    assert matrix.shape[0] == len(sample_markets)
    assert matrix.shape[1] > 0


def test_find_similar_pairs_returns_sorted(sample_markets: list[Market]) -> None:
    embedder = Embedder(min_similarity=0.0)
    pairs = embedder.find_similar_pairs(sample_markets)
    sims = [s for _, _, s in pairs]
    assert sims == sorted(sims, reverse=True)


def test_election_markets_similar(sample_markets: list[Market]) -> None:
    """Two presidential election markets should have higher similarity than unrelated."""
    embedder = Embedder(min_similarity=0.0)
    matrix = embedder.embed_markets(sample_markets)
    # mkt-001: presidential election A, mkt-003: presidential election B
    idx = {m.id: i for i, m in enumerate(sample_markets)}
    sim_election = cosine_similarity(matrix[idx["mkt-001"]], matrix[idx["mkt-003"]])
    sim_unrelated = cosine_similarity(matrix[idx["mkt-001"]], matrix[idx["mkt-005"]])
    assert sim_election > sim_unrelated
