"""Phase 4 unit tests — execution analysis and profitability gate."""

from __future__ import annotations

import pytest

from polymarket_arb.execution_analysis.fee_model import total_fee
from polymarket_arb.execution_analysis.liquidity import (
    available_size_at_price,
    check_liquidity,
    estimate_fill_price,
)
from polymarket_arb.execution_analysis.profitability import compute_net_profit, gate_candidates
from polymarket_arb.execution_analysis.slippage_model import estimate_slippage
from polymarket_arb.storage.models import ArbCandidate, Market, MarketRelation, OrderBook, OrderBookLevel
from polymarket_arb.utils.errors import InsufficientLiquidityError


def make_ob(market_id: str, bids: list, asks: list) -> OrderBook:
    return OrderBook(
        market_id=market_id,
        bids=[OrderBookLevel(price=p, size=s) for p, s in bids],
        asks=[OrderBookLevel(price=p, size=s) for p, s in asks],
    )


# ── fees ──────────────────────────────────────────────────────────────────────

def test_taker_fee() -> None:
    fee = total_fee(100.0, is_taker=True)
    assert fee == pytest.approx(2.0)  # 2% default


def test_maker_fee() -> None:
    fee = total_fee(100.0, is_taker=False)
    assert fee == pytest.approx(0.0)  # 0% default


# ── liquidity ─────────────────────────────────────────────────────────────────

def test_available_size_buy() -> None:
    ob = make_ob("m", [], [(55, 500), (56, 300)])
    size = available_size_at_price(ob.asks, price_limit=55.5, side="BUY")
    assert size == 500


def test_check_liquidity_sufficient() -> None:
    ob = make_ob("m", [], [(55, 1000)])
    assert check_liquidity(ob, desired_size=500, side="BUY", price_limit=56) is True


def test_check_liquidity_insufficient() -> None:
    ob = make_ob("m", [], [(55, 100)])
    assert check_liquidity(ob, desired_size=500, side="BUY", price_limit=56) is False


def test_estimate_fill_price_buy() -> None:
    ob = make_ob("m", [], [(55, 500), (56, 500)])
    fill = estimate_fill_price(ob, desired_size=1000, side="BUY")
    assert fill == pytest.approx(55.5)


def test_estimate_fill_price_insufficient_raises() -> None:
    ob = make_ob("m", [], [(55, 100)])
    with pytest.raises(InsufficientLiquidityError):
        estimate_fill_price(ob, desired_size=500, side="BUY")


# ── slippage ──────────────────────────────────────────────────────────────────

def test_slippage_positive_for_buy() -> None:
    ob = make_ob("m", [], [(56, 1000)])
    slip = estimate_slippage(ob, desired_size=100, side="BUY", mid_price=55.0)
    assert slip > 0


# ── profitability gate ────────────────────────────────────────────────────────

def make_candidate(gross: float = 20.0) -> ArbCandidate:
    market_a = Market("a", "Q a", 70, 30, 100_000)
    market_b = Market("b", "Q b", 50, 50, 100_000)
    rel = MarketRelation("a", "b", "subset", 0.9)
    return ArbCandidate(
        markets=[market_a, market_b],
        relation=rel,
        gross_profit=gross,
        net_profit=0.0,
        confidence=0.9,
        rationale="test",
        trade_legs=[
            {"market_id": "a", "side": "BUY",  "outcome": "YES", "price": 70},
            {"market_id": "b", "side": "SELL", "outcome": "YES", "price": 50},
        ],
    )


def test_compute_net_profit_no_ob() -> None:
    c = make_candidate(20.0)
    net = compute_net_profit(c, order_books={}, trade_size=100.0)
    # gross=20*1=20, fee≈2*2=4, slippage fallback=2*1=2 → net ≈ 14
    assert net < 20.0


def test_gate_passes_high_profit() -> None:
    c = make_candidate(100.0)
    passed = gate_candidates([c], order_books={}, trade_size=100.0, min_net_profit=1.0)
    assert len(passed) == 1


def test_gate_blocks_low_profit() -> None:
    c = make_candidate(0.1)
    passed = gate_candidates([c], order_books={}, trade_size=100.0, min_net_profit=5.0)
    assert len(passed) == 0
