"""Detect impossible probability combinations."""

from __future__ import annotations

from polymarket_arb.logic.constraints import check_constraints
from polymarket_arb.logic.relation_graph import RelationGraph
from polymarket_arb.monitoring.logger import get_logger
from polymarket_arb.storage.models import ConstraintViolation

logger = get_logger(__name__)

_MIN_GAP = float(__import__("os").getenv("MIN_VIOLATION_GAP", "0.02"))


def detect_impossible_probabilities(
    graph: RelationGraph,
    min_gap: float = _MIN_GAP,
) -> list[ConstraintViolation]:
    """Scan all relations in the graph and return constraint violations."""
    violations: list[ConstraintViolation] = []

    for relation in graph.all_relations():
        market_a = graph.get_market(relation.market_a_id)
        market_b = graph.get_market(relation.market_b_id)
        if market_a is None or market_b is None:
            continue

        found = check_constraints(market_a, market_b, relation)
        for v in found:
            if v.gap >= min_gap:
                violations.append(v)
                logger.info(
                    "Violation: %s [%s] gap=%.3f",
                    v.constraint, relation.relation, v.gap,
                )

    logger.info("Total violations detected: %d", len(violations))
    return violations
