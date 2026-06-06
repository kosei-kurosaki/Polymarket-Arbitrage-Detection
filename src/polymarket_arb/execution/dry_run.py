"""Dry-run executor — simulate orders without submission."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from polymarket_arb.execution.order_builder import build_orders
from polymarket_arb.monitoring.logger import get_logger
from polymarket_arb.storage.models import ArbCandidate

logger = get_logger(__name__)


def dry_run(
    candidates: list[ArbCandidate],
    report_dir: Path = Path("data/reports"),
    trade_size: float = 100.0,
) -> Path:
    """Simulate all candidates and write a dry-run report."""
    report_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(tz=timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    path = report_dir / f"dry_run_{ts}.json"

    report: list[dict] = []
    for c in candidates:
        orders = build_orders(c, size=trade_size)
        breakdown = getattr(c, "profit_breakdown", {})
        report.append({
            "classification": c.classification,
            "verification_note": c.verification_note,
            "markets": [m.id for m in c.markets],
            "questions": [m.question for m in c.markets],
            "urls": [
                f"https://polymarket.com/market/{m.slug}" if m.slug else f"https://polymarket.com/markets?id={m.id}"
                for m in c.markets
            ],
            "relation": c.relation.relation,
            "direction": c.relation.direction,
            "confidence": c.relation.confidence,
            "gross_profit": c.gross_profit,
            "net_profit": c.net_profit,
            "profit_breakdown": breakdown,
            "rationale": c.rationale,
            "lore": c.relation.rationale,
            "orders": orders,
            "status": "DRY_RUN",
        })
        logger.info(
            "[DRY_RUN] %s | net=%.2f | %s",
            c.relation.relation, c.net_profit, c.rationale[:80],
        )

    path.write_text(json.dumps({"timestamp": ts, "candidates": report}, indent=2))
    logger.info("Dry-run report: %s", path)
    return path
