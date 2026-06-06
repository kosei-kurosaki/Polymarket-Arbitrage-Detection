"""Script: pretty-print the latest dry-run report."""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPORT_DIR = Path("data/reports")
MIN_NET_PROFIT = 3.0


def fmt_side(side: str) -> str:
    return "↑BUY " if side == "BUY" else "↓SELL"


def main() -> None:
    reports = sorted(REPORT_DIR.glob("dry_run_*.json"))
    if not reports:
        print("No reports found.")
        return

    report = json.loads(reports[-1].read_text())
    total = len(report["candidates"])

    print("=" * 70)
    print(f"  Dry-Run Report  |  {report['timestamp']}  |  {total} candidate(s)")
    print("=" * 70)

    if total == 0:
        print("  No arbitrage candidates detected.")
        return

    for i, c in enumerate(report["candidates"], 1):
        net = c["net_profit"]
        verdict = "✓ PASS" if net > MIN_NET_PROFIT else f"✗ OUT  (≤ ${MIN_NET_PROFIT:.0f})"
        rel = c["relation"].upper()
        conf = c["confidence"]
        cls = c.get("classification", "directional_trade").upper()
        cls_icon = "🔒 ARBITRAGE" if cls == "ARBITRAGE" else "📊 DIRECTIONAL_TRADE"

        print(f"\n[{i}]  {rel}  |  {cls_icon}  |  conf={conf:.2f}  |  {verdict}")
        print("-" * 70)

        # Markets
        urls = c.get("urls", [])
        for idx, (mid, q) in enumerate(zip(c["markets"], c.get("questions", c["markets"]))):
            url = urls[idx] if idx < len(urls) else ""
            print(f"  Market {mid}  {url}")
            print(f"    Q: {q}")

        # Verification result
        vnote = c.get("verification_note", "")
        if vnote:
            print(f"\n  Verify : {vnote}")

        # Relation logic
        lore = c.get("lore", "")
        if lore:
            print(f"  Logic  : {lore}")
        print(f"  Content: {c['rationale']}")

        # Trade legs
        print(f"\n  Trades (size={c.get('profit_breakdown', {}).get('trade_size', 100):.0f} shares each):")
        for leg in c.get("orders", []):
            print(
                f"    {fmt_side(leg['side'])} {leg['outcome']} "
                f"@ {leg['price']:.1f}¢  [{leg['market_id']}]"
            )

        # Net profit formula
        bd = c.get("profit_breakdown", {})
        if bd:
            print(f"\n  Calculation:")
            print(f"    Gap      : {c['gross_profit']:.3f} pts × {bd.get('trade_size',100):.0f} shares")
            print(f"    Gross    : ${bd.get('gross_usd', c['gross_profit']):.2f}")
            print(f"    Fees     : -${bd.get('total_fee_usd', 0):.2f}  (2% taker × {len(c.get('orders',[]))} legs)")
            print(f"    Slippage : -${bd.get('total_slippage_usd', 0):.2f}")
            print(f"    ─────────────────────────────")
            print(f"    Net      : ${net:.2f}  ← {'PASS ✓' if net > MIN_NET_PROFIT else f'OUT ✗ (threshold ${MIN_NET_PROFIT:.0f})'}")
        else:
            print(f"\n  Net profit: ${net:.2f}")

    print("\n" + "=" * 70)
    passed = sum(1 for c in report["candidates"] if c["net_profit"] > MIN_NET_PROFIT)
    arb = sum(1 for c in report["candidates"] if c.get("classification") == "arbitrage" and c["net_profit"] > MIN_NET_PROFIT)
    dir_t = sum(1 for c in report["candidates"] if c.get("classification") != "arbitrage" and c["net_profit"] > MIN_NET_PROFIT)
    print(f"  Result: {passed}/{total} passed  |  🔒 Arbitrage: {arb}  |  📊 Directional: {dir_t}  (threshold: net > ${MIN_NET_PROFIT:.0f})")
    print("=" * 70)


if __name__ == "__main__":
    main()
