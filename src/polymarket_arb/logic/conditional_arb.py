"""Generate ArbCandidate list from constraint violations."""

from __future__ import annotations

from polymarket_arb.logic.impossibility import detect_impossible_probabilities
from polymarket_arb.logic.relation_graph import RelationGraph
from polymarket_arb.monitoring.logger import get_logger
from polymarket_arb.storage.models import ArbCandidate, ConstraintViolation
from polymarket_arb.utils.math import implied_probability

logger = get_logger(__name__)


def _gross_profit_from_violation(v: ConstraintViolation) -> float:
    """Approximate gross profit (cents) from exploiting a gap."""
    return v.gap * 100.0


def violations_to_candidates(
    violations: list[ConstraintViolation],
) -> list[ArbCandidate]:
    """Convert constraint violations into preliminary ArbCandidate objects."""
    candidates: list[ArbCandidate] = []

    for v in violations:
        assert v.market_a is not None and v.market_b is not None
        gross = _gross_profit_from_violation(v)
        p_a = implied_probability(v.market_a.yes_price)
        p_b = implied_probability(v.market_b.yes_price)

        if v.relation.relation in ("subset", "conditional"):
            # v.market_a = subset (overpriced), v.market_b = superset (underpriced)
            # Sell the overpriced subset, Buy the underpriced superset
            legs = [
                {"market_id": v.market_a.id, "side": "SELL", "outcome": "YES", "price": v.market_a.yes_price},
                {"market_id": v.market_b.id, "side": "BUY",  "outcome": "YES", "price": v.market_b.yes_price},
            ]
        elif v.relation.relation == "mutex":
            # P(A) + P(B) > 1 → sell YES on both
            legs = [
                {"market_id": v.market_a.id, "side": "SELL", "outcome": "YES", "price": v.market_a.yes_price},
                {"market_id": v.market_b.id, "side": "SELL", "outcome": "YES", "price": v.market_b.yes_price},
            ]
        else:
            legs = []

        candidate = ArbCandidate(
            markets=[v.market_a, v.market_b],
            relation=v.relation,
            gross_profit=gross,
            net_profit=0.0,  # filled in by profitability module
            confidence=v.relation.confidence,
            rationale=(
                f"{v.relation.relation.upper()}: {v.constraint} violated by {v.gap:.3f}. "
                f"P(A)={p_a:.3f}, P(B)={p_b:.3f}"
            ),
            trade_legs=legs,
        )
        candidates.append(candidate)

    logger.info("Generated %d arb candidates from violations", len(candidates))
    return candidates


def detect_conditional_arb(graph: RelationGraph) -> list[ArbCandidate]:
    """Full pipeline: violations → candidates (without profitability gate)."""
    violations = detect_impossible_probabilities(graph)
    return violations_to_candidates(violations)
