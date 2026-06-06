"""Human approval gate — must be passed before live execution."""

from __future__ import annotations

from polymarket_arb.monitoring.logger import get_logger
from polymarket_arb.storage.models import ArbCandidate
from polymarket_arb.utils.errors import ApprovalRequired

logger = get_logger(__name__)


def request_approval(candidates: list[ArbCandidate]) -> list[ArbCandidate]:
    """Prompt operator for each candidate. Returns approved list."""
    approved: list[ArbCandidate] = []
    for c in candidates:
        print("\n" + "=" * 60)
        print(f"CANDIDATE: {c.relation.relation.upper()}")
        print(f"Markets:   {[m.id for m in c.markets]}")
        print(f"Gross:     ${c.gross_profit:.2f}")
        print(f"Net:       ${c.net_profit:.2f}")
        print(f"Confidence: {c.confidence:.2f}")
        print(f"Rationale: {c.rationale}")
        print()
        answer = input("Approve this trade? [y/N]: ").strip().lower()
        if answer == "y":
            approved.append(c)
            logger.info("Trade APPROVED by operator: %s", [m.id for m in c.markets])
        else:
            logger.info("Trade REJECTED by operator: %s", [m.id for m in c.markets])

    if not approved:
        raise ApprovalRequired("No candidates approved by operator")
    return approved


def auto_reject_all(candidates: list[ArbCandidate]) -> list[ArbCandidate]:
    """Reject all without prompting — used in automated dry-run tests."""
    logger.info("Auto-rejecting %d candidates (test mode)", len(candidates))
    return []
