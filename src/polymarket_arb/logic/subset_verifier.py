"""Verify strict subset relationships via LLM before classifying as arbitrage."""

from __future__ import annotations

import json
import os
from pathlib import Path

from openai import AsyncOpenAI

from polymarket_arb.monitoring.logger import get_logger
from polymarket_arb.storage.models import ArbCandidate, ClassificationType

logger = get_logger(__name__)

_SYSTEM_PROMPT = """You are a prediction market resolution expert.

Your task: determine whether Market A's resolution condition is strictly contained
within Market B's — i.e., whether "A resolves YES" necessarily implies "B resolves YES"
under the actual rules and competition format.

Check carefully:
- Multi-round voting systems (2-round elections, playoffs): winning round 1 ≠ prerequisite for winning overall
- Threshold markets ("above $X"): higher threshold does NOT require the lower-threshold event first
- Exact-count markets ("exactly N"): independent events, not subsets
- Different resolution oracles or dates that could diverge

Output JSON only:
{
  "is_strict_subset": true | false,
  "direction": "a_implies_b" | "b_implies_a" | "neither",
  "reason": "one concise sentence",
  "classification": "arbitrage" | "directional_trade"
}

Use "arbitrage" ONLY when you are certain the implication is strict by competition rules.
Use "directional_trade" when there is any realistic scenario where the supposed subset wins without the superset.
"""


def _build_user_message(candidate: ArbCandidate) -> str:
    m = candidate.markets
    a, b = m[0], m[1]
    return (
        f"Market A: {a.question}  (current price: {a.yes_price:.1f}¢)\n"
        f"Market B: {b.question}  (current price: {b.yes_price:.1f}¢)\n\n"
        f"Claimed relation: {candidate.relation.relation} "
        f"direction={candidate.relation.direction}\n"
        f"Claimed subset: {'A' if candidate.relation.direction == 'a_sub_b' else 'B'} "
        f"is the more specific event.\n\n"
        "Verify: does the claimed subset's YES resolution strictly imply the superset's YES?"
    )


class SubsetVerifier:
    """Use LLM to verify subset resolution conditions after candidate generation."""

    def __init__(self, model: str = "gpt-4o-mini") -> None:
        self.model = model
        self._client = AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY", ""))

    async def verify(self, candidate: ArbCandidate) -> ArbCandidate:
        """Return candidate with classification and verification_note set."""
        if candidate.relation.relation == "mutex":
            candidate.classification = "arbitrage"
            candidate.verification_note = "Mutex: no resolution condition verification needed."
            return candidate

        try:
            response = await self._client.chat.completions.create(
                model=self.model,
                max_tokens=256,
                messages=[
                    {"role": "system", "content": _SYSTEM_PROMPT},
                    {"role": "user", "content": _build_user_message(candidate)},
                ],
            )
            text = (response.choices[0].message.content or "").strip()
            result = json.loads(text)
        except Exception as exc:
            logger.warning("Verification failed for candidate: %s", exc)
            candidate.classification = "directional_trade"
            candidate.verification_note = f"Verification error — defaulting to directional_trade."
            return candidate

        classification: ClassificationType = (
            "arbitrage" if result.get("classification") == "arbitrage" else "directional_trade"
        )
        reason = result.get("reason", "")
        candidate.classification = classification
        candidate.verification_note = reason
        logger.info(
            "Verified [%s]: %s | %s",
            classification.upper(),
            [m.id for m in candidate.markets],
            reason,
        )
        return candidate

    async def verify_all(self, candidates: list[ArbCandidate]) -> list[ArbCandidate]:
        """Verify all candidates concurrently."""
        import asyncio
        return list(await asyncio.gather(*[self.verify(c) for c in candidates]))
