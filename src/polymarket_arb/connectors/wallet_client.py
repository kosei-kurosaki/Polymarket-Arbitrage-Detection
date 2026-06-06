"""Wallet client — stub for Phase 5."""

from __future__ import annotations

import os


class WalletClient:
    """Polymarket wallet operations. Not used until Phase 5."""

    def __init__(self, private_key: str | None = None) -> None:
        self._private_key = private_key or os.getenv("POLYMARKET_PRIVATE_KEY", "")
        if not self._private_key:
            raise ValueError("POLYMARKET_PRIVATE_KEY not set")

    def get_address(self) -> str:
        """Derive wallet address from private key. Stub."""
        raise NotImplementedError("Phase 5 only")

    async def submit_order(self, order: dict) -> dict:
        """Submit a signed order. Phase 5 only."""
        raise NotImplementedError("Phase 5 only")
