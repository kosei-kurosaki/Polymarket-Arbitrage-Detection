"""Polymarket fee model."""

from __future__ import annotations

import os
from pathlib import Path

import yaml

_FEE_CONFIG_PATH = Path(os.getenv("FEE_CONFIG_PATH", "agent_config/config/fees.yaml"))

# Defaults if config not found
_TAKER_FEE = 0.02   # 2%
_MAKER_FEE = 0.00   # 0%


def _load_fees() -> dict:
    if _FEE_CONFIG_PATH.exists():
        return yaml.safe_load(_FEE_CONFIG_PATH.read_text()) or {}
    return {}


def taker_fee_rate() -> float:
    return float(_load_fees().get("taker_fee", _TAKER_FEE))


def maker_fee_rate() -> float:
    return float(_load_fees().get("maker_fee", _MAKER_FEE))


def total_fee(notional: float, is_taker: bool = True) -> float:
    """Return fee amount in USD for a given notional."""
    rate = taker_fee_rate() if is_taker else maker_fee_rate()
    return notional * rate
