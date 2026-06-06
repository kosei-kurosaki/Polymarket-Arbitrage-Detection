"""Fetch order books for a list of markets."""

from __future__ import annotations

import asyncio

from polymarket_arb.connectors.clob_client import ClobClient
from polymarket_arb.monitoring.logger import get_logger
from polymarket_arb.storage.models import Market, OrderBook

logger = get_logger(__name__)

_CONCURRENCY = 5        # conservative: avoid Cloudflare IP block
_REQUEST_INTERVAL = 0.1  # 100ms between requests within each worker


async def load_order_books(
    client: ClobClient,
    markets: list[Market],
) -> dict[str, OrderBook]:
    """Return {market_id: OrderBook} for all markets with a clob_token_yes."""
    sem = asyncio.Semaphore(_CONCURRENCY)
    results: dict[str, OrderBook] = {}

    async def fetch_one(market: Market) -> None:
        token_id = market.clob_token_yes
        if not token_id:
            return
        async with sem:
            await asyncio.sleep(_REQUEST_INTERVAL)
            try:
                ob = await client.fetch_order_book(token_id)
                ob.market_id = market.id
                results[market.id] = ob
            except Exception as exc:
                logger.warning("Order book fetch failed for %s: %s", market.id, exc)

    await asyncio.gather(*[fetch_one(m) for m in markets])
    logger.info("Fetched %d order books", len(results))
    return results
