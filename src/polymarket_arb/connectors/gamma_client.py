"""Gamma API client — market metadata."""

from __future__ import annotations

import os
from typing import Any

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from polymarket_arb.monitoring.logger import get_logger
from polymarket_arb.storage.models import Market
from polymarket_arb.utils.errors import APIError, RateLimitError

logger = get_logger(__name__)

_DEFAULT_BASE = "https://gamma-api.polymarket.com"


class GammaClient:
    """Async HTTP client for the Polymarket Gamma API."""

    def __init__(
        self,
        base_url: str | None = None,
        api_key: str | None = None,
        timeout: float = 30.0,
    ) -> None:
        self._base_url = (base_url or os.getenv("POLYMARKET_GAMMA_BASE_URL", _DEFAULT_BASE)).rstrip("/")
        self._api_key = api_key or os.getenv("POLYMARKET_API_KEY", "")
        self._timeout = timeout
        self._client: httpx.AsyncClient | None = None

    async def __aenter__(self) -> "GammaClient":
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

    async def fetch_markets(
        self,
        limit: int = 100,
        offset: int = 0,
        active: bool = True,
    ) -> list[Market]:
        """Fetch a page of markets from Gamma API."""
        params: dict[str, Any] = {"limit": limit, "offset": offset}
        if active:
            params["active"] = "true"
        data = await self._get("/markets", params=params)
        markets = data if isinstance(data, list) else data.get("markets", [])
        return [_parse_gamma_market(m) for m in markets]

    async def fetch_market(self, market_id: str) -> Market:
        """Fetch a single market by ID."""
        data = await self._get(f"/markets/{market_id}")
        return _parse_gamma_market(data)


def _parse_gamma_market(raw: dict[str, Any]) -> Market:
    """Parse Gamma API response dict into Market.

    Gamma returns outcomes/outcomePrices as JSON-encoded strings, e.g.:
      outcomes: '["Yes", "No"]'
      outcomePrices: '["0.515", "0.485"]'
    """
    import json as _json

    outcomes_raw = raw.get("outcomes", "[]")
    prices_raw = raw.get("outcomePrices", "[]")
    token_ids_raw = raw.get("clobTokenIds", "[]")

    if isinstance(outcomes_raw, str):
        outcomes_raw = _json.loads(outcomes_raw)
    if isinstance(prices_raw, str):
        prices_raw = _json.loads(prices_raw)
    if isinstance(token_ids_raw, str):
        token_ids_raw = _json.loads(token_ids_raw)

    yes_price = no_price = 50.0
    clob_token_yes = clob_token_no = ""
    for i, (name, price_str) in enumerate(zip(outcomes_raw, prices_raw)):
        price = float(price_str) * 100
        token_id = str(token_ids_raw[i]) if i < len(token_ids_raw) else ""
        if str(name).lower() == "yes":
            yes_price = price
            clob_token_yes = token_id
        elif str(name).lower() == "no":
            no_price = price
            clob_token_no = token_id

    return Market(
        id=str(raw.get("id", "")),
        question=str(raw.get("question", raw.get("title", ""))),
        yes_price=yes_price,
        no_price=no_price,
        volume=float(raw.get("volume", 0)),
        condition_id=str(raw.get("conditionId", raw.get("condition_id", ""))),
        end_date=str(raw.get("endDate", raw.get("end_date", ""))),
        active=bool(raw.get("active", True)),
        clob_token_yes=clob_token_yes,
        clob_token_no=clob_token_no,
        slug=str(raw.get("slug", "")),
    )
