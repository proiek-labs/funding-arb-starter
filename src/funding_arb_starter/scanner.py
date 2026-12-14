"""Read-only CLI scanner for cross-venue funding arbitrage opportunities."""

from __future__ import annotations

import argparse
from typing import Any, Sequence

from dotenv import load_dotenv

from funding_arb_starter.client import ProiekQuantClient


def filter_opportunities(
    rows: Sequence[dict[str, Any]],
    min_net_apr: float = 15.0,
    max_breakeven_hours: float | None = 48.0,
) -> list[dict[str, Any]]:
    """Filter API spread rows by minimum Net APR and optional breakeven cap."""
    out: list[dict[str, Any]] = []
    for row in rows:
        net_apr = float(row.get("net_spread_apr", 0))
        if net_apr < min_net_apr:
            continue
        be_raw = row.get("breakeven_hours")
        if max_breakeven_hours is not None and be_raw is not None:
            if float(be_raw) > max_breakeven_hours:
                continue
        out.append(row)
    return out


def format_table(rows: Sequence[dict[str, Any]]) -> str:
    """Format opportunities as an aligned monospace terminal table."""
    if not rows:
        return "No opportunities matched the configured filters."

    header = f"{'ASSET':<8} {'ROUTE':<26} {'GROSS APR':>11} {'NET APR':>11} {'BE (H)':>8} {'L2 SIZE':>8}"
    sep = "-" * len(header)
    lines = [header, sep]
    for r in rows:
        route = f"L:{r['long_venue']} / S:{r['short_venue']}"
        gross = f"{float(r['gross_spread_apr']):+.2f}%"
        net = f"{float(r['net_spread_apr']):+.2f}%"
        be = f"{float(r['breakeven_hours']):.1f}" if r.get("breakeven_hours") is not None else "—"
        size = "$50k+" if r.get("executable_50k") else ("$10k+" if r.get("executable_10k") else "low")
        lines.append(f"{r['symbol']:<8} {route:<26} {gross:>11} {net:>11} {be:>8} {size:>8}")
    return "\n".join(lines)


def main() -> None:
    load_dotenv()
    parser = argparse.ArgumentParser(
        description="Read-only cross-venue funding arbitrage scanner (Proiek Quant API)"
    )
    parser.add_argument("--min-net-apr", type=float, default=15.0)
    parser.add_argument("--max-breakeven-hours", type=float, default=48.0)
    parser.add_argument("--size", choices=["any", "10k", "50k"], default="10k")
    parser.add_argument("--limit", type=int, default=20)
    args = parser.parse_args()

    with ProiekQuantClient() as client:
        res = client.get_spreads(
            min_net_apr=args.min_net_apr,
            executable_10k=args.size in ("10k", "50k"),
            executable_50k=args.size == "50k",
            limit=args.limit,
        )
        filtered = filter_opportunities(
            res.get("data", []),
            min_net_apr=args.min_net_apr,
            max_breakeven_hours=args.max_breakeven_hours,
        )
        meta = res.get("meta", {})
        print(
            f"Proiek Quant Scanner | plan={meta.get('plan')} | delay={meta.get('delay_minutes')}m | "
            f"captured_at={meta.get('captured_at')}"
        )
        print(format_table(filtered))


if __name__ == "__main__":
    main()
