"""Math utilities for probability and pricing."""

from __future__ import annotations


def clamp(value: float, lo: float = 0.0, hi: float = 1.0) -> float:
    """Clamp value to [lo, hi]."""
    return max(lo, min(hi, value))


def mid_price(yes_price: float, no_price: float) -> float:
    """Implied mid from yes/no prices."""
    return yes_price / (yes_price + no_price)


def implied_probability(price: float) -> float:
    """Convert CLOB limit-order price (cents) to probability."""
    return clamp(price / 100.0)


def probability_to_price(prob: float) -> float:
    """Convert probability to cents price."""
    return clamp(prob) * 100.0


def expected_value(edge: float, stake: float, odds: float) -> float:
    """Simple EV = edge * stake * odds."""
    return edge * stake * odds


def kelly_fraction(edge: float, odds: float) -> float:
    """Full Kelly fraction. Caller should use fractional Kelly."""
    if odds <= 0 or edge <= 0:
        return 0.0
    return edge / odds
