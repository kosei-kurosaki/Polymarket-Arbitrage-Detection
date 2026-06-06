"""Probability constraint definitions for each relation type."""

from __future__ import annotations

from dataclasses import dataclass

from polymarket_arb.storage.models import ConstraintViolation, Market, MarketRelation
from polymarket_arb.utils.math import implied_probability


@dataclass
class Constraint:
    description: str   # human-readable, e.g. "P(subset) <= P(superset)"
    violated: bool
    gap: float         # magnitude of violation (positive = violated)


_MAX_SUBSET_PRICE_RATIO = 3.0  # skip if claimed-subset is 3x+ pricier than superset


def _subset_violation(
    subset_market: Market,
    superset_market: Market,
    relation: MarketRelation,
    label: str,
) -> ConstraintViolation | None:
    """Return violation if P(subset) > P(superset), else None.

    Skips when the claimed subset is 3x+ more expensive than the superset —
    that magnitude indicates a direction error from the LLM, not a real mispricing.
    (Real arb gaps are small; direction errors produce ratios of 5–10x or more.)
    """
    p_sub = implied_probability(subset_market.yes_price)
    p_sup = implied_probability(superset_market.yes_price)
    gap = p_sub - p_sup
    if gap <= 0:
        return None
    if p_sup > 0 and (p_sub / p_sup) > _MAX_SUBSET_PRICE_RATIO:
        return None  # price ratio too large → likely direction error
    return ConstraintViolation(
        relation=relation,
        constraint=label,
        gap=gap,
        market_a=subset_market,
        market_b=superset_market,
    )


def check_constraints(
    market_a: Market,
    market_b: Market,
    relation: MarketRelation,
) -> list[ConstraintViolation]:
    """Return any violated constraints for the given relation."""
    p_a = implied_probability(market_a.yes_price)
    p_b = implied_probability(market_b.yes_price)
    violations: list[ConstraintViolation] = []

    if relation.relation in ("subset", "conditional"):
        # direction must be explicitly set; skip if unknown to avoid false positives
        if relation.direction == "none":
            pass
        elif relation.direction == "b_sub_a":
            v = _subset_violation(market_b, market_a, relation, "P(B) <= P(A)")
            if v:
                violations.append(v)
        else:  # a_sub_b
            v = _subset_violation(market_a, market_b, relation, "P(A) <= P(B)")
            if v:
                violations.append(v)

    elif relation.relation == "mutex":
        # A ∩ B = ∅  →  P(A) + P(B) ≤ 1
        total = p_a + p_b
        gap = total - 1.0
        if gap > 0:
            violations.append(ConstraintViolation(
                relation=relation,
                constraint=f"P(A)+P(B)={total:.3f} > 1  [{market_a.yes_price:.1f}¢ + {market_b.yes_price:.1f}¢]",
                gap=gap,
                market_a=market_a,
                market_b=market_b,
            ))

    return violations
