"""Emergency stop — halt all activity immediately."""

from __future__ import annotations

import os
import signal
import sys
from pathlib import Path

from polymarket_arb.monitoring.logger import get_logger

logger = get_logger(__name__)

_KILL_FLAG = Path(os.getenv("KILL_SWITCH_FLAG", "data/.kill_switch"))


def activate() -> None:
    """Write kill flag and raise SystemExit."""
    _KILL_FLAG.parent.mkdir(parents=True, exist_ok=True)
    _KILL_FLAG.touch()
    logger.critical("KILL SWITCH ACTIVATED — all operations halted")
    sys.exit(1)


def is_active() -> bool:
    """Return True if kill switch has been activated."""
    return _KILL_FLAG.exists()


def clear() -> None:
    """Remove kill flag to resume operations."""
    if _KILL_FLAG.exists():
        _KILL_FLAG.unlink()
        logger.info("Kill switch cleared")
