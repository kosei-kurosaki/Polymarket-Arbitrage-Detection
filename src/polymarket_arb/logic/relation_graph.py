"""Market relation graph — index relations for fast lookup."""

from __future__ import annotations

from collections import defaultdict

from polymarket_arb.storage.models import Market, MarketRelation


class RelationGraph:
    """Bidirectional lookup of market relations."""

    def __init__(self) -> None:
        self._markets: dict[str, Market] = {}
        self._relations: dict[tuple[str, str], MarketRelation] = {}
        self._adjacency: dict[str, list[str]] = defaultdict(list)

    def add_market(self, market: Market) -> None:
        self._markets[market.id] = market

    def add_relation(self, relation: MarketRelation) -> None:
        key = (relation.market_a_id, relation.market_b_id)
        self._relations[key] = relation
        self._adjacency[relation.market_a_id].append(relation.market_b_id)
        self._adjacency[relation.market_b_id].append(relation.market_a_id)

    def get_market(self, market_id: str) -> Market | None:
        return self._markets.get(market_id)

    def get_relation(self, a_id: str, b_id: str) -> MarketRelation | None:
        return self._relations.get((a_id, b_id)) or self._relations.get((b_id, a_id))

    def neighbors(self, market_id: str) -> list[Market]:
        return [
            self._markets[nid]
            for nid in self._adjacency.get(market_id, [])
            if nid in self._markets
        ]

    def all_relations(self) -> list[MarketRelation]:
        return list(self._relations.values())

    @classmethod
    def build(cls, markets: list[Market], relations: list[MarketRelation]) -> "RelationGraph":
        g = cls()
        for m in markets:
            g.add_market(m)
        for r in relations:
            g.add_relation(r)
        return g
