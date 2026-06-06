"""LLM-based market relation classifier."""

from __future__ import annotations

import json
import os
from pathlib import Path

from openai import AsyncOpenAI

from polymarket_arb.monitoring.logger import get_logger
from polymarket_arb.storage.models import DirectionType, Market, MarketRelation, RelationType

logger = get_logger(__name__)

_MIN_CONFIDENCE = float(os.getenv("CLASSIFIER_MIN_CONFIDENCE", "0.7"))
_PROMPT_PATH = Path(os.getenv(
    "RELATION_PROMPT_PATH",
    "agent_config/prompts/relation_extraction.md",
))


def _load_system_prompt() -> str:
    if _PROMPT_PATH.exists():
        return _PROMPT_PATH.read_text().strip()
    return (
        "You are a prediction market analyst. "
        "Classify the logical relationship between two markets."
    )


def _build_user_message(market_a: Market, market_b: Market) -> str:
    return (
        f"Market A: {market_a.question}\n"
        f"Market B: {market_b.question}\n\n"
        "Classify the relationship. Output JSON only:\n"
        '{"relation": "subset|mutex|conditional|independent", "confidence": 0.0, "rationale": "..."}'
    )


class RelationClassifier:
    """Classify pairs of markets using OpenAI."""

    def __init__(
        self,
        model: str = "gpt-4o-mini",
        min_confidence: float = _MIN_CONFIDENCE,
    ) -> None:
        self.model = model
        self.min_confidence = min_confidence
        self._client = AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY", ""))
        self._system_prompt = _load_system_prompt()

    async def classify(self, market_a: Market, market_b: Market) -> MarketRelation | None:
        """Return MarketRelation if confidence >= threshold, else None."""
        response = await self._client.chat.completions.create(
            model=self.model,
            max_tokens=256,
            messages=[
                {"role": "system", "content": self._system_prompt},
                {"role": "user", "content": _build_user_message(market_a, market_b)},
            ],
        )
        text = response.choices[0].message.content or ""
        text = text.strip()
        try:
            result = json.loads(text)
        except json.JSONDecodeError as exc:
            logger.warning("LLM returned non-JSON for (%s, %s): %s", market_a.id, market_b.id, text[:100])
            return None

        raw_relation = result.get("relation", "independent")
        confidence: float = float(result.get("confidence", 0.0))
        rationale: str = result.get("rationale", "")
        raw_dir = result.get("direction", "none")

        # LLM sometimes puts direction value in the relation field — recover gracefully
        if raw_relation in ("a_sub_b", "b_sub_a"):
            direction: DirectionType = raw_relation
            relation: RelationType = "subset"
        else:
            direction = raw_dir if raw_dir in ("a_sub_b", "b_sub_a") else "none"
            relation = raw_relation if raw_relation in ("subset", "mutex", "conditional", "independent") else None  # type: ignore[assignment]

        if relation is None:
            logger.warning("Unknown relation type: %s", raw_relation)
            return None

        if confidence < self.min_confidence:
            logger.debug(
                "Low confidence %.2f for (%s, %s) — skipping",
                confidence, market_a.id, market_b.id,
            )
            return None

        return MarketRelation(
            market_a_id=market_a.id,
            market_b_id=market_b.id,
            relation=relation,
            confidence=confidence,
            rationale=rationale,
            direction=direction,
        )

    async def classify_pairs(
        self,
        pairs: list[tuple[Market, Market, float]],
        concurrency: int = 5,
    ) -> list[MarketRelation]:
        """Classify all pairs concurrently; return only high-confidence relations."""
        sem = __import__("asyncio").Semaphore(concurrency)
        results: list[MarketRelation | None] = [None] * len(pairs)

        async def classify_one(idx: int, market_a: Market, market_b: Market) -> None:
            async with sem:
                rel = await self.classify(market_a, market_b)
                results[idx] = rel
                if rel is not None:
                    logger.info(
                        "Classified (%s, %s) → %s dir=%s (%.2f)",
                        market_a.id, market_b.id, rel.relation, rel.direction, rel.confidence,
                    )

        await __import__("asyncio").gather(
            *[classify_one(i, a, b) for i, (a, b, _) in enumerate(pairs)]
        )
        return [r for r in results if r is not None]
