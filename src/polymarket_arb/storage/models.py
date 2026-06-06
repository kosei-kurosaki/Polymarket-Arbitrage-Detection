"""Core domain data types — do not change after Phase 1."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal


@dataclass
class Market:
    """A single binary-outcome Polymarket market."""

    id: str
    question: str
    yes_price: float   # cents (0–100)
    no_price: float    # cents (0–100)
    volume: float      # USD
    condition_id: str = ""
    end_date: str = ""
    active: bool = True
    clob_token_yes: str = ""  # YES token ID for CLOB order book lookup
    clob_token_no: str = ""   # NO token ID
    slug: str = ""            # URL slug for polymarket.com/market/{slug}


@dataclass
class OrderBookLevel:
    price: float  # cents
    size: float   # shares


@dataclass
class OrderBook:
    market_id: str
    bids: list[OrderBookLevel] = field(default_factory=list)  # YES bids
    asks: list[OrderBookLevel] = field(default_factory=list)  # YES asks


RelationType = Literal["subset", "mutex", "conditional", "independent"]
# subset/conditional only: "a_sub_b" means A⊆B (P(A)≤P(B)), "b_sub_a" means B⊆A
DirectionType = Literal["a_sub_b", "b_sub_a", "none"]


@dataclass
class MarketRelation:
    """LLM-classified relationship between two markets."""

    market_a_id: str
    market_b_id: str
    relation: RelationType
    confidence: float  # 0.0–1.0
    rationale: str = ""
    direction: DirectionType = "none"  # which market is the subset


@dataclass
class ConstraintViolation:
    """A detected impossible-probability violation."""

    relation: MarketRelation
    constraint: str       # e.g. "P(A) <= P(B)"
    gap: float            # magnitude of violation
    market_a: Market | None = None
    market_b: Market | None = None


ClassificationType = Literal["arbitrage", "directional_trade"]


@dataclass
class ArbCandidate:
    """A tradeable arbitrage opportunity."""

    markets: list[Market]
    relation: MarketRelation
    gross_profit: float
    net_profit: float   # after fees and slippage
    confidence: float
    rationale: str
    trade_legs: list[dict] = field(default_factory=list)
    classification: ClassificationType = "directional_trade"
    verification_note: str = ""  # why strict subset holds or doesn't
