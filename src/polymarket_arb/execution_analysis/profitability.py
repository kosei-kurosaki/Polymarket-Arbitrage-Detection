"""Profitability gate — net profit after fees and slippage."""

from __future__ import annotations

import os

from polymarket_arb.execution_analysis.fee_model import total_fee
from polymarket_arb.execution_analysis.slippage_model import slippage_cost_usd
from polymarket_arb.monitoring.logger import get_logger
from polymarket_arb.storage.models import ArbCandidate, OrderBook

logger = get_logger(__name__)

_MIN_NET_PROFIT = float(os.getenv("MIN_NET_PROFIT_USD", "3.0"))
_DEFAULT_TRADE_SIZE = float(os.getenv("DEFAULT_TRADE_SIZE", "100.0"))


def compute_net_profit_with_breakdown(
    candidate: ArbCandidate,
    order_books: dict[str, OrderBook],
    trade_size: float = _DEFAULT_TRADE_SIZE,
) -> dict:
    """Return profit breakdown dict with formula components."""
    gross_usd = candidate.gross_profit * (trade_size / 100.0)
    leg_details = []
    total_fee_usd = 0.0
    total_slip_usd = 0.0

    for leg in candidate.trade_legs:
        mkt_id = leg["market_id"]
        side = leg["side"]
        price = float(leg["price"])
        notional = trade_size * price / 100.0
        ob = order_books.get(mkt_id)

        fee = total_fee(notional, is_taker=True)
        slip = 0.0
        if ob is not None:
            try:
                slip = slippage_cost_usd(ob, trade_size, side, price)
            except Exception as exc:
                logger.warning("Slippage estimate failed for %s: %s", mkt_id, exc)
                slip = trade_size * 0.01
        else:
            slip = trade_size * 0.01  # 1% fallback when no order book

        total_fee_usd += fee
        total_slip_usd += slip
        leg_details.append({
            "market_id": mkt_id,
            "side": side,
            "price_cents": price,
            "notional_usd": round(notional, 2),
            "fee_usd": round(fee, 2),
            "slippage_usd": round(slip, 2),
        })

    net_usd = gross_usd - total_fee_usd - total_slip_usd
    return {
        "trade_size": trade_size,
        "gross_usd": round(gross_usd, 2),
        "total_fee_usd": round(total_fee_usd, 2),
        "total_slippage_usd": round(total_slip_usd, 2),
        "net_usd": round(net_usd, 2),
        "formula": (
            f"gross ${gross_usd:.2f}"
            f" − fees ${total_fee_usd:.2f}"
            f" − slippage ${total_slip_usd:.2f}"
            f" = net ${net_usd:.2f}"
        ),
        "legs": leg_details,
    }


def compute_net_profit(
    candidate: ArbCandidate,
    order_books: dict[str, OrderBook],
    trade_size: float = _DEFAULT_TRADE_SIZE,
) -> float:
    return compute_net_profit_with_breakdown(candidate, order_books, trade_size)["net_usd"]


def gate_candidates(
    candidates: list[ArbCandidate],
    order_books: dict[str, OrderBook],
    trade_size: float = _DEFAULT_TRADE_SIZE,
    min_net_profit: float = _MIN_NET_PROFIT,
) -> list[ArbCandidate]:
    """Return only candidates with net_profit > min_net_profit."""
    passed: list[ArbCandidate] = []
    for c in candidates:
        breakdown = compute_net_profit_with_breakdown(c, order_books, trade_size)
        c.net_profit = breakdown["net_usd"]
        c.profit_breakdown = breakdown  # type: ignore[attr-defined]
        verdict = "PASS ✓" if c.net_profit > min_net_profit else f"OUT (≤ ${min_net_profit:.0f})"
        logger.info(
            "Gate %s | %s | markets=%s",
            verdict, breakdown["formula"], [m.id for m in c.markets],
        )
        if c.net_profit > min_net_profit:
            passed.append(c)
    logger.info("%d/%d candidates passed profitability gate", len(passed), len(candidates))
    return passed
