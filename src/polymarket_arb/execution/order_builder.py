"""Build order parameters from ArbCandidate trade legs."""

from __future__ import annotations

from polymarket_arb.storage.models import ArbCandidate


def build_orders(candidate: ArbCandidate, size: float = 100.0) -> list[dict]:
    """Return list of order dicts ready for submission or dry-run."""
    orders = []
    for leg in candidate.trade_legs:
        orders.append({
            "market_id": leg["market_id"],
            "side": leg["side"],
            "outcome": leg["outcome"],
            "price": leg["price"],
            "size": size,
            "order_type": "LIMIT",
        })
    return orders
