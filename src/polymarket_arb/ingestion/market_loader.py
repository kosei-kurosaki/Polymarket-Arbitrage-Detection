"""Fetch and aggregate market list from Gamma API."""

from __future__ import annotations

from polymarket_arb.connectors.gamma_client import GammaClient
from polymarket_arb.monitoring.logger import get_logger
from polymarket_arb.storage.models import Market

logger = get_logger(__name__)

_PAGE_SIZE = 100


async def load_all_markets(
    client: GammaClient,
    max_markets: int = 500,
    active_only: bool = True,
) -> list[Market]:
    """Paginate Gamma API and return up to max_markets active markets."""
    markets: list[Market] = []
    offset = 0

    while len(markets) < max_markets:
        batch = await client.fetch_markets(
            limit=min(_PAGE_SIZE, max_markets - len(markets)),
            offset=offset,
            active=active_only,
        )
        if not batch:
            break
        markets.extend(batch)
        offset += len(batch)
        logger.info("Loaded %d markets so far", len(markets))
        if len(batch) < _PAGE_SIZE:
            break

    logger.info("Total markets loaded: %d", len(markets))
    return markets
