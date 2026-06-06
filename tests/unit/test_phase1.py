"""Phase 1 unit tests — connectors and ingestion."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from polymarket_arb.ingestion.snapshot_writer import load_snapshot, write_snapshot
from polymarket_arb.storage.models import Market, OrderBook, OrderBookLevel
from polymarket_arb.utils.math import clamp, implied_probability, mid_price


# ── fixtures ──────────────────────────────────────────────────────────────────

FIXTURE_PATH = Path(__file__).parent.parent / "fixtures" / "markets.json"


@pytest.fixture
def fixture_data() -> dict:
    return json.loads(FIXTURE_PATH.read_text())


@pytest.fixture
def sample_markets(fixture_data: dict) -> list[Market]:
    return [Market(**m) for m in fixture_data["markets"]]


# ── data model ────────────────────────────────────────────────────────────────

def test_market_fields(sample_markets: list[Market]) -> None:
    m = sample_markets[0]
    assert m.id == "mkt-001"
    assert m.yes_price == 55.0
    assert m.no_price == 45.0
    assert m.active is True


def test_fixtures_cover_all_required_fields(sample_markets: list[Market]) -> None:
    for m in sample_markets:
        assert m.id
        assert m.question
        assert 0 <= m.yes_price <= 100
        assert 0 <= m.no_price <= 100


# ── math utils ────────────────────────────────────────────────────────────────

def test_clamp() -> None:
    assert clamp(-0.1) == 0.0
    assert clamp(1.1) == 1.0
    assert clamp(0.5) == 0.5


def test_implied_probability() -> None:
    assert implied_probability(50) == pytest.approx(0.5)
    assert implied_probability(75) == pytest.approx(0.75)
    assert implied_probability(110) == pytest.approx(1.0)  # clamped


def test_mid_price() -> None:
    assert mid_price(55, 45) == pytest.approx(55 / 100)


# ── snapshot writer ────────────────────────────────────────────────────────────

def test_write_and_load_snapshot(sample_markets: list[Market]) -> None:
    ob = OrderBook(
        market_id="mkt-001",
        bids=[OrderBookLevel(price=54.5, size=1000)],
        asks=[OrderBookLevel(price=55.5, size=800)],
    )
    with tempfile.TemporaryDirectory() as tmp:
        path = write_snapshot(sample_markets, {"mkt-001": ob}, snapshot_dir=Path(tmp))
        assert path.exists()
        loaded_markets, loaded_books = load_snapshot(path)

    assert len(loaded_markets) == len(sample_markets)
    assert loaded_markets[0].id == "mkt-001"
    assert "mkt-001" in loaded_books
    assert loaded_books["mkt-001"].bids[0].price == 54.5


def test_snapshot_json_has_timestamp(sample_markets: list[Market]) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        path = write_snapshot(sample_markets, snapshot_dir=Path(tmp))
        data = json.loads(path.read_text())
    assert "timestamp" in data
    assert "markets" in data


# ── gamma client parsing ──────────────────────────────────────────────────────

def test_gamma_parse_market() -> None:
    from polymarket_arb.connectors.gamma_client import _parse_gamma_market
    # Gamma API returns outcomes/prices as JSON-encoded strings
    raw = {
        "id": "x",
        "question": "Will X happen?",
        "outcomes": '["Yes", "No"]',
        "outcomePrices": '["0.6", "0.4"]',
        "clobTokenIds": '["token-yes-123", "token-no-456"]',
        "volume": 100000,
        "conditionId": "cond-x",
        "endDate": "2025-01-01",
        "active": True,
    }
    m = _parse_gamma_market(raw)
    assert m.id == "x"
    assert m.yes_price == pytest.approx(60.0)
    assert m.no_price == pytest.approx(40.0)
    assert m.clob_token_yes == "token-yes-123"


# ── clob order book parsing ───────────────────────────────────────────────────

def test_clob_parse_order_book() -> None:
    from polymarket_arb.connectors.clob_client import _parse_order_book
    raw = {
        "bids": [{"price": "0.545", "size": "1000"}],
        "asks": [{"price": "0.555", "size": "800"}],
    }
    ob = _parse_order_book("mkt-001", raw)
    assert ob.market_id == "mkt-001"
    assert ob.bids[0].price == pytest.approx(54.5)
    assert ob.asks[0].price == pytest.approx(55.5)
