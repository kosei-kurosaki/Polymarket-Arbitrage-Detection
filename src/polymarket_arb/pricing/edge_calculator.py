"""Expected value and edge sizing."""

from __future__ import annotations

from polymarket_arb.utils.math import implied_probability, kelly_fraction


def compute_edge(market_price: float, theoretical_price: float) -> float:
    """Edge = theoretical - market price, in probability space."""
    return implied_probability(theoretical_price) - implied_probability(market_price)


def position_size(
    edge: float,
    bankroll: float,
    kelly_fraction_override: float = 0.25,
    max_position: float = 1000.0,
) -> float:
    """Fractional Kelly position size, capped at max_position."""
    if edge <= 0:
        return 0.0
    odds = 1.0 / max(implied_probability(edge * 100), 1e-6)
    full_kelly = kelly_fraction(edge, odds)
    size = bankroll * full_kelly * kelly_fraction_override
    return min(size, max_position)
