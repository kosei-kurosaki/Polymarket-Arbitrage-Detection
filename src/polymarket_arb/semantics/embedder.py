"""Embedding generation and cosine-similarity pair extraction."""

from __future__ import annotations

import os
from typing import TYPE_CHECKING

import numpy as np

from polymarket_arb.monitoring.logger import get_logger
from polymarket_arb.semantics.normalizer import normalize
from polymarket_arb.storage.models import Market

if TYPE_CHECKING:
    pass

logger = get_logger(__name__)

_MIN_SIMILARITY = float(os.getenv("EMBEDDING_MIN_SIMILARITY", "0.6"))


def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    denom = np.linalg.norm(a) * np.linalg.norm(b)
    if denom == 0:
        return 0.0
    return float(np.dot(a, b) / denom)


class Embedder:
    """Generate embeddings and find similar market pairs."""

    def __init__(self, min_similarity: float = _MIN_SIMILARITY) -> None:
        self.min_similarity = min_similarity
        self._model: object = None

    def _get_model(self) -> object:
        """Lazy-load sklearn TF-IDF as a fallback embedding model."""
        if self._model is None:
            from sklearn.feature_extraction.text import TfidfVectorizer
            self._model = TfidfVectorizer(
                ngram_range=(1, 2),
                min_df=1,
                max_features=10_000,
            )
        return self._model

    def embed_markets(self, markets: list[Market]) -> np.ndarray:
        """Return (N, D) embedding matrix. Rows align with markets list."""
        model = self._get_model()
        from sklearn.feature_extraction.text import TfidfVectorizer
        assert isinstance(model, TfidfVectorizer)
        texts = [normalize(m.question) for m in markets]
        matrix = model.fit_transform(texts).toarray()
        return matrix.astype(np.float32)

    def find_similar_pairs(
        self,
        markets: list[Market],
        embeddings: np.ndarray | None = None,
    ) -> list[tuple[Market, Market, float]]:
        """Return list of (market_a, market_b, similarity) above threshold."""
        if embeddings is None:
            embeddings = self.embed_markets(markets)

        pairs: list[tuple[Market, Market, float]] = []
        n = len(markets)
        for i in range(n):
            for j in range(i + 1, n):
                sim = cosine_similarity(embeddings[i], embeddings[j])
                if sim >= self.min_similarity:
                    pairs.append((markets[i], markets[j], sim))

        pairs.sort(key=lambda x: x[2], reverse=True)
        logger.info("Found %d similar pairs (threshold=%.2f)", len(pairs), self.min_similarity)
        return pairs
