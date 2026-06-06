"""CLOB API client — prices and order books."""

from __future__ import annotations

import os
from typing import Any

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from polymarket_arb.monitoring.logger import get_logger
from polymarket_arb.storage.models import Market, OrderBook, OrderBookLevel
from polymarket_arb.utils.errors import APIError, RateLimitError

logger = get_logger(__name__)

_DEFAULT_BASE = "https://clob.polymarket.com"


class ClobClient:
    """Async HTTP client for the Polymarket CLOB API."""

    def __init__(
        self,
        base_url: str | None = None,
        api_key: str | None = None,
        timeout: float = 30.0,
    ) -> None:
        self._base_url = (base_url or os.getenv("POLYMARKET_CLOB_BASE_URL", _DEFAULT_BASE)).rstrip("/")
        self._api_key = api_key or os.getenv("POLYMARKET_API_KEY", "")
        self._timeout = timeout
        self._client: httpx.AsyncClient | None = None

    async def __aenter__(self) -> "ClobClient":
        headers: dict[str, str] = {"Accept": "application/json"}
        if self._api_key:
            headers["Authorization"] = f"Bearer {self._api_key}"
        self._client = httpx.AsyncClient(
            base_url=self._base_url,
            headers=headers,
            timeout=self._timeout,
        )
        return self

    async def __aexit__(self, *_: Any) -> None:
        if self._client:
            await self._client.aclose()

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=10))
    async def _get(self, path: str, params: dict | None = None) -> Any:
        assert self._client, "Use as async context manager"
        response = await self._client.get(path, params=params)
        if response.status_code == 429:
            raise RateLimitError(429, "rate limited")
        if response.status_code >= 400:
            raise APIError(response.status_code, response.text[:200])
        return response.json()

    async def fetch_price(self, token_id: str) -> float:
        """Return current mid price (cents) for a token."""
        data = await self._get(f"/price", params={"token_id": token_id, "side": "BUY"})
        return float(data.get("price", 0)) * 100

    async def fetch_market_price(self, condition_id: str) -> tuple[float, float]:
        """Return (yes_price_cents, no_price_cents) for a condition."""
        data = await self._get(f"/markets/{condition_id}")
        tokens = data.get("tokens", [])
        yes_price = no_price = 50.0
        for token in tokens:
            outcome = str(token.get("outcome", "")).lower()
            price = float(token.get("price", 0.5)) * 100
            if outcome == "yes":
                yes_price = price
            elif outcome == "no":
                no_price = price
        return yes_price, no_price

    async def fetch_order_book(self, token_id: str) -> OrderBook:
        """Fetch order book for a YES token."""
        data = await self._get(f"/book", params={"token_id": token_id})
        return _parse_order_book(token_id, data)

    async def enrich_market_prices(self, market: Market) -> Market:
        """Return market with refreshed prices from CLOB."""
        if not market.condition_id:
            return market
        yes_price, no_price = await self.fetch_market_price(market.condition_id)
        return Market(
            id=market.id,
            question=market.question,
            yes_price=yes_price,
            no_price=no_price,
            volume=market.volume,
            condition_id=market.condition_id,
            end_date=market.end_date,
            active=market.active,
        )


def _parse_order_book(market_id: str, raw: dict[str, Any]) -> OrderBook:
    bids = [
        OrderBookLevel(price=float(b["price"]) * 100, size=float(b["size"]))
        for b in raw.get("bids", [])
    ]
    asks = [
        OrderBookLevel(price=float(a["price"]) * 100, size=float(a["size"]))
        for a in raw.get("asks", [])
    ]
    return OrderBook(market_id=market_id, bids=bids, asks=asks)
