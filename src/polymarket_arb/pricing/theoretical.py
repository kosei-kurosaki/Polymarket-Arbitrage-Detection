"""Theoretical price calculation from probability constraints."""

from __future__ import annotations

from polymarket_arb.storage.models import Market, MarketRelation
from polymarket_arb.utils.math import implied_probability, probability_to_price


def theoretical_price_subset(child: Market, parent: Market) -> float:
    """For A ⊆ B, theoretical YES price of A is at most P(B)."""
    return parent.yes_price


def theoretical_price_mutex(market_a: Market, market_b: Market) -> tuple[float, float]:
    """For mutex markets, prices should satisfy P(A)+P(B) ≤ 100 cents."""
    p_a = implied_probability(market_a.yes_price)
    p_b = implied_probability(market_b.yes_price)
    total = p_a + p_b
    if total <= 1.0:
        return market_a.yes_price, market_b.yes_price
    # Scale down proportionally
    scale = 1.0 / total
    return probability_to_price(p_a * scale), probability_to_price(p_b * scale)


def theoretical_price(
    market: Market,
    relation: MarketRelation,
    counterpart: Market,
) -> float:
    """Return implied theoretical YES price given relation to counterpart."""
    if relation.relation == "subset":
        if market.id == relation.market_a_id:
            return theoretical_price_subset(market, counterpart)
        return market.yes_price
    if relation.relation == "mutex":
        ta, tb = theoretical_price_mutex(market, counterpart)
        return ta if market.id == relation.market_a_id else tb
    return market.yes_price
