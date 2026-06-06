"""Agent loop orchestrator — wires Phases 1-4 into a continuous loop."""

from __future__ import annotations

import os
from pathlib import Path

from polymarket_arb.execution.dry_run import dry_run
from polymarket_arb.execution.kill_switch import is_active
from polymarket_arb.execution_analysis.profitability import gate_candidates
from polymarket_arb.ingestion.snapshot_writer import latest_snapshot, load_snapshot
from polymarket_arb.logic.conditional_arb import detect_conditional_arb
from polymarket_arb.logic.relation_graph import RelationGraph
from polymarket_arb.logic.subset_verifier import SubsetVerifier
from polymarket_arb.monitoring.logger import get_logger
from polymarket_arb.semantics.classifier import RelationClassifier
from polymarket_arb.semantics.embedder import Embedder
from polymarket_arb.storage.models import ArbCandidate, Market, OrderBook

logger = get_logger(__name__)

_TRADE_SIZE = float(os.getenv("DEFAULT_TRADE_SIZE", "100.0"))
_MIN_NET_PROFIT = float(os.getenv("MIN_NET_PROFIT_USD", "5.0"))


class AgentRunner:
    """Orchestrates the full detection pipeline."""

    def __init__(
        self,
        snapshot_dir: Path = Path("data/snapshots"),
        report_dir: Path = Path("data/reports"),
    ) -> None:
        self.snapshot_dir = snapshot_dir
        self.report_dir = report_dir
        self._embedder = Embedder()
        self._classifier = RelationClassifier()
        self._verifier = SubsetVerifier()

    async def run_once(self) -> Path | None:
        """Execute one full cycle. Returns dry-run report path or None."""
        if is_active():
            logger.critical("Kill switch active — aborting")
            return None

        # Phase 1: Load data
        markets, order_books = await self._load_data()
        if not markets:
            logger.warning("No markets loaded")
            return None

        # Phase 2: Classify relations
        relations = await self._classify(markets)
        if not relations:
            logger.info("No market relations found")
            return None

        # Phase 3: Detect arbitrage
        graph = RelationGraph.build(markets, relations)
        candidates = detect_conditional_arb(graph)
        if not candidates:
            logger.info("No arbitrage candidates detected")
            return None

        # Phase 4: Gate profitability
        gated = gate_candidates(candidates, order_books, _TRADE_SIZE, _MIN_NET_PROFIT)
        if not gated:
            logger.info("No candidates passed profitability gate")
            return None

        # Phase 4.5: Verify subset resolution conditions
        verified = await self._verifier.verify_all(gated)
        arb_count = sum(1 for c in verified if c.classification == "arbitrage")
        dir_count = sum(1 for c in verified if c.classification == "directional_trade")
        logger.info("Verification: %d arbitrage, %d directional_trade", arb_count, dir_count)

        # Phase 5: Dry run (include both classifications)
        report_path = dry_run(verified, self.report_dir, _TRADE_SIZE)
        return report_path

    async def _load_data(self) -> tuple[list[Market], dict[str, OrderBook]]:
        snap = latest_snapshot(self.snapshot_dir)
        if snap:
            logger.info("Loading snapshot: %s", snap)
            return load_snapshot(snap)
        logger.warning("No snapshot found — run collect_markets.py first")
        return [], {}

    async def _classify(self, markets: list[Market]):
        embeddings = self._embedder.embed_markets(markets)
        pairs = self._embedder.find_similar_pairs(markets, embeddings)
        return await self._classifier.classify_pairs(pairs)
