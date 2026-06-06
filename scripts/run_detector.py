"""Script: run arbitrage detection on latest snapshot."""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from dotenv import load_dotenv
load_dotenv()

from polymarket_arb.agents.runner import AgentRunner


async def main() -> None:
    runner = AgentRunner()
    report = await runner.run_once()
    if report:
        print(f"Report: {report}")
    else:
        print("No profitable candidates found.")


if __name__ == "__main__":
    asyncio.run(main())
