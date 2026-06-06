"""Slippage estimation from order book depth."""

from __future__ import annotations

from polymarket_arb.execution_analysis.liquidity import estimate_fill_price
from polymarket_arb.storage.models import OrderBook


def estimate_slippage(
    order_book: OrderBook,
    desired_size: float,
    side: str,
    mid_price: float,
) -> float:
    """Return slippage in cents (fill_price - mid_price, positive = adverse)."""
    fill_price = estimate_fill_price(order_book, desired_size, side)
    if side == "BUY":
        return fill_price - mid_price
    return mid_price - fill_price


def slippage_cost_usd(
    order_book: OrderBook,
    desired_size: float,
    side: str,
    mid_price: float,
) -> float:
    """Slippage cost in USD for a trade of desired_size shares."""
    slip_cents = estimate_slippage(order_book, desired_size, side, mid_price)
    return (slip_cents / 100.0) * desired_size
