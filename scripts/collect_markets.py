"""Script: fetch markets from Gamma+CLOB and write snapshot."""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from dotenv import load_dotenv
load_dotenv()

from polymarket_arb.connectors.clob_client import ClobClient
from polymarket_arb.connectors.gamma_client import GammaClient
from polymarket_arb.ingestion.market_loader import load_all_markets
from polymarket_arb.ingestion.orderbook_loader import load_order_books
from polymarket_arb.ingestion.snapshot_writer import write_snapshot


async def main() -> None:
    async with GammaClient() as gamma, ClobClient() as clob:
        markets = await load_all_markets(gamma, max_markets=1000)
        order_books = await load_order_books(clob, markets)
        path = write_snapshot(markets, order_books)
    print(f"Snapshot written: {path}")


if __name__ == "__main__":
    asyncio.run(main())
