"""Phase 3 unit tests — logic and constraint detection."""

from __future__ import annotations

import pytest

from polymarket_arb.logic.conditional_arb import detect_conditional_arb, violations_to_candidates
from polymarket_arb.logic.constraints import check_constraints
from polymarket_arb.logic.impossibility import detect_impossible_probabilities
from polymarket_arb.logic.relation_graph import RelationGraph
from polymarket_arb.storage.models import Market, MarketRelation


def make_market(id: str, yes: float, no: float) -> Market:
    return Market(id=id, question=f"Q {id}", yes_price=yes, no_price=no, volume=100_000)


def make_relation(a: str, b: str, rel: str, conf: float = 0.9, direction: str = "none") -> MarketRelation:
    from polymarket_arb.storage.models import DirectionType
    dir_val: DirectionType = direction if direction in ("a_sub_b", "b_sub_a") else "none"
    return MarketRelation(market_a_id=a, market_b_id=b, relation=rel, confidence=conf, direction=dir_val)


# ── constraints ───────────────────────────────────────────────────────────────

def test_subset_violation_a_sub_b() -> None:
    # a_sub_b: P(A) <= P(B) required. A=70 > B=50 → violated
    a = make_market("a", 70, 30)
    b = make_market("b", 50, 50)
    rel = make_relation("a", "b", "subset", direction="a_sub_b")
    viols = check_constraints(a, b, rel)
    assert len(viols) == 1
    assert viols[0].gap == pytest.approx(0.2, abs=0.01)


def test_subset_no_violation_a_sub_b() -> None:
    a = make_market("a", 40, 60)
    b = make_market("b", 60, 40)
    rel = make_relation("a", "b", "subset", direction="a_sub_b")
    assert check_constraints(a, b, rel) == []


def test_subset_direction_none_skipped() -> None:
    # direction="none" → skip (avoid false positives)
    a = make_market("a", 70, 30)
    b = make_market("b", 50, 50)
    rel = make_relation("a", "b", "subset", direction="none")
    assert check_constraints(a, b, rel) == []


def test_subset_direction_error_skipped_by_ratio() -> None:
    # A=7.5¢ >> B=0.7¢ (ratio ~10x): Fed cuts direction error pattern → skip
    a = make_market("a", 7.5, 92.5)   # "2 cuts" wrongly labelled as subset
    b = make_market("b", 0.7, 99.3)   # "5 cuts"
    rel = make_relation("a", "b", "subset", direction="a_sub_b")
    assert check_constraints(a, b, rel) == []  # ratio > 3x → skipped


def test_subset_real_violation_not_filtered() -> None:
    # A=32¢ > B=28¢ (ratio 1.14x): small gap → real violation, not filtered
    a = make_market("a", 32, 68)
    b = make_market("b", 28, 72)
    rel = make_relation("a", "b", "subset", direction="a_sub_b")
    viols = check_constraints(a, b, rel)
    assert len(viols) == 1


def test_mutex_violation() -> None:
    # 60% + 60% = 120% > 100%
    a = make_market("a", 60, 40)
    b = make_market("b", 60, 40)
    rel = make_relation("a", "b", "mutex")
    viols = check_constraints(a, b, rel)
    assert len(viols) == 1
    assert viols[0].gap == pytest.approx(0.2, abs=0.01)


def test_mutex_no_violation() -> None:
    a = make_market("a", 40, 60)
    b = make_market("b", 40, 60)
    rel = make_relation("a", "b", "mutex")
    assert check_constraints(a, b, rel) == []


# ── relation graph ─────────────────────────────────────────────────────────────

def test_graph_build_and_lookup() -> None:
    markets = [make_market("x", 50, 50), make_market("y", 60, 40)]
    relations = [make_relation("x", "y", "conditional")]
    g = RelationGraph.build(markets, relations)
    assert g.get_market("x") is not None
    rel = g.get_relation("x", "y")
    assert rel is not None
    assert rel.relation == "conditional"


def test_graph_bidirectional_lookup() -> None:
    markets = [make_market("x", 50, 50), make_market("y", 60, 40)]
    relations = [make_relation("x", "y", "mutex")]
    g = RelationGraph.build(markets, relations)
    assert g.get_relation("y", "x") is not None


# ── impossibility detector ────────────────────────────────────────────────────

def test_detect_impossible_subset() -> None:
    markets = [make_market("a", 70, 30), make_market("b", 50, 50)]
    relations = [make_relation("a", "b", "subset", direction="a_sub_b")]
    g = RelationGraph.build(markets, relations)
    viols = detect_impossible_probabilities(g, min_gap=0.01)
    assert len(viols) == 1


def test_detect_no_violation_when_consistent() -> None:
    markets = [make_market("a", 30, 70), make_market("b", 60, 40)]
    relations = [make_relation("a", "b", "subset", direction="a_sub_b")]
    g = RelationGraph.build(markets, relations)
    viols = detect_impossible_probabilities(g)
    assert len(viols) == 0


# ── conditional arb ───────────────────────────────────────────────────────────

def test_violations_to_candidates() -> None:
    a = make_market("a", 70, 30)
    b = make_market("b", 50, 50)
    markets = [a, b]
    relations = [make_relation("a", "b", "subset", direction="a_sub_b")]
    g = RelationGraph.build(markets, relations)
    viols = detect_impossible_probabilities(g, min_gap=0.01)
    candidates = violations_to_candidates(viols)
    assert len(candidates) == 1
    c = candidates[0]
    assert c.gross_profit > 0
    assert len(c.trade_legs) == 2


def test_candidate_net_profit_initially_zero() -> None:
    a = make_market("a", 70, 30)
    b = make_market("b", 50, 50)
    markets = [a, b]
    relations = [make_relation("a", "b", "subset", direction="a_sub_b")]
    g = RelationGraph.build(markets, relations)
    candidates = detect_conditional_arb(g)
    assert all(c.net_profit == 0.0 for c in candidates)


def test_subset_direction_b_sub_a_violation() -> None:
    # B=70%, A=50%: direction=b_sub_a means P(B) <= P(A) required
    a = make_market("a", 50, 50)
    b = make_market("b", 70, 30)
    rel = make_relation("a", "b", "subset", direction="b_sub_a")
    viols = check_constraints(a, b, rel)
    assert len(viols) == 1
    assert viols[0].gap == pytest.approx(0.2, abs=0.01)


def test_subset_direction_b_sub_a_no_violation() -> None:
    # B=30%, A=60%: P(B) <= P(A) → satisfied
    a = make_market("a", 60, 40)
    b = make_market("b", 30, 70)
    rel = make_relation("a", "b", "subset", direction="b_sub_a")
    assert check_constraints(a, b, rel) == []


def test_newsom_correct_pricing_no_violation() -> None:
    # "wins nomination" (A, 24.35¢) vs "wins election" (B, 15.95¢)
    # direction=b_sub_a: election ⊆ nomination → P(B=election) <= P(A=nomination)
    # 15.95 <= 24.35 → no violation (correct market pricing)
    nomination = make_market("nom", 24.35, 75.65)
    election = make_market("elec", 15.95, 84.05)
    rel = make_relation("nom", "elec", "subset", direction="b_sub_a")
    assert check_constraints(nomination, election, rel) == []


def test_subset_trade_legs_direction() -> None:
    # subset violation: subset market should be SELL, superset should be BUY
    a = make_market("a", 70, 30)  # subset, overpriced
    b = make_market("b", 50, 50)  # superset
    markets = [a, b]
    relations = [make_relation("a", "b", "subset", direction="a_sub_b")]
    g = RelationGraph.build(markets, relations)
    viols = detect_impossible_probabilities(g, min_gap=0.01)
    candidates = violations_to_candidates(viols)
    assert len(candidates) == 1
    legs = {leg["market_id"]: leg["side"] for leg in candidates[0].trade_legs}
    assert legs["a"] == "SELL"  # subset is overpriced → sell
    assert legs["b"] == "BUY"   # superset is underpriced → buy
