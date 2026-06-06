"""Liquidity checks against order book depth."""

from __future__ import annotations

from polymarket_arb.storage.models import OrderBook, OrderBookLevel
from polymarket_arb.utils.errors import InsufficientLiquidityError


def available_size_at_price(
    levels: list[OrderBookLevel],
    price_limit: float,
    side: str,  # "BUY" or "SELL"
) -> float:
    """Sum available size up to price_limit."""
    total = 0.0
    for level in levels:
        if side == "BUY" and level.price <= price_limit:
            total += level.size
        elif side == "SELL" and level.price >= price_limit:
            total += level.size
    return total


def check_liquidity(
    order_book: OrderBook,
    desired_size: float,
    side: str,
    price_limit: float,
) -> bool:
    """Return True if sufficient liquidity exists."""
    levels = order_book.asks if side == "BUY" else order_book.bids
    available = available_size_at_price(levels, price_limit, side)
    return available >= desired_size


def estimate_fill_price(
    order_book: OrderBook,
    desired_size: float,
    side: str,
) -> float:
    """VWAP fill price for a market order of desired_size."""
    levels = order_book.asks if side == "BUY" else order_book.bids
    remaining = desired_size
    total_cost = 0.0
    total_filled = 0.0

    for level in sorted(levels, key=lambda l: l.price if side == "BUY" else -l.price):
        fill = min(remaining, level.size)
        total_cost += fill * level.price
        total_filled += fill
        remaining -= fill
        if remaining <= 0:
            break

    if total_filled < desired_size:
        raise InsufficientLiquidityError(
            f"Only {total_filled:.0f} of {desired_size:.0f} shares available"
        )
    return total_cost / total_filled if total_filled > 0 else 0.0
