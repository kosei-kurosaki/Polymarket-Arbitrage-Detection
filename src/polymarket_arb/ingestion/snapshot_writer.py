"""Persist market snapshots to disk as JSON."""

from __future__ import annotations

import dataclasses
import json
import os
from datetime import datetime, timezone
from pathlib import Path

from polymarket_arb.monitoring.logger import get_logger
from polymarket_arb.storage.models import Market, OrderBook

logger = get_logger(__name__)

_SNAPSHOT_DIR = Path(os.getenv("SNAPSHOT_DIR", "data/snapshots"))


def _to_dict(obj: object) -> object:
    """Recursively convert dataclasses to dicts for JSON serialization."""
    if dataclasses.is_dataclass(obj) and not isinstance(obj, type):
        return {k: _to_dict(v) for k, v in dataclasses.asdict(obj).items()}
    if isinstance(obj, list):
        return [_to_dict(i) for i in obj]
    return obj


def write_snapshot(
    markets: list[Market],
    order_books: dict[str, OrderBook] | None = None,
    snapshot_dir: Path | None = None,
) -> Path:
    """Write a timestamped JSON snapshot and return its path."""
    out_dir = snapshot_dir or _SNAPSHOT_DIR
    out_dir.mkdir(parents=True, exist_ok=True)

    ts = datetime.now(tz=timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    path = out_dir / f"snapshot_{ts}.json"

    payload: dict = {
        "timestamp": ts,
        "markets": [_to_dict(m) for m in markets],
    }
    if order_books:
        payload["order_books"] = {k: _to_dict(v) for k, v in order_books.items()}

    path.write_text(json.dumps(payload, indent=2))
    logger.info("Snapshot written: %s (%d markets)", path, len(markets))
    return path


def load_snapshot(path: Path) -> tuple[list[Market], dict[str, OrderBook]]:
    """Load a previously written snapshot."""
    data = json.loads(path.read_text())
    markets = [Market(**m) for m in data.get("markets", [])]
    order_books: dict[str, OrderBook] = {}
    for mkt_id, ob_data in data.get("order_books", {}).items():
        from polymarket_arb.storage.models import OrderBookLevel
        order_books[mkt_id] = OrderBook(
            market_id=ob_data["market_id"],
            bids=[OrderBookLevel(**b) for b in ob_data.get("bids", [])],
            asks=[OrderBookLevel(**a) for a in ob_data.get("asks", [])],
        )
    return markets, order_books


def latest_snapshot(snapshot_dir: Path | None = None) -> Path | None:
    """Return path to the most recent snapshot, or None."""
    out_dir = snapshot_dir or _SNAPSHOT_DIR
    files = sorted(out_dir.glob("snapshot_*.json"))
    return files[-1] if files else None
