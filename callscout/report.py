"""Console report for scan results."""

from __future__ import annotations

import json
from dataclasses import asdict

from .scan import ScanResult

DISCLAIMER = (
    "This is a screener, not financial advice. No signal predicts the future;\n"
    "options can expire worthless. Validate signals on paper before risking money."
)


def render(results: list[ScanResult], universe_label: str, min_score: float = 0) -> str:
    lines: list[str] = []
    shown = [r for r in results if r.score >= min_score]
    alerts = [r for r in shown if r.is_alert]

    lines.append(f"CallScout — universe: {universe_label} "
                 f"({len(results)} scanned, {len(alerts)} alert(s))")
    lines.append("=" * 72)

    if not shown:
        lines.append("No tickers above the minimum score. Quiet tape today.")
    for r in shown:
        flag = "ALERT" if r.is_alert else "     "
        lines.append(f"[{flag}] {r.symbol:<6} score {r.score:5.1f}   spot {r.spot:.2f}")
        lines.append(f"        technical {r.technical.score:5.1f} | "
                     f"options flow {r.options_flow.score:5.1f} | "
                     f"news {r.news.score:5.1f}")
        for reason in r.reasons:
            lines.append(f"        - {reason}")
        if r.call:
            c = r.call
            lines.append(
                f"        >> suggested call: {c.contract}  "
                f"strike {c.strike:g} exp {c.expiry} ({c.dte} DTE)"
            )
            lines.append(
                f"           mid {c.mid:.2f} (bid {c.bid:.2f}/ask {c.ask:.2f}, "
                f"OI {c.open_interest})  ~${c.cost_per_contract:,.0f}/contract"
            )
            lines.append(
                f"           breakeven {c.breakeven:.2f} "
                f"({c.breakeven_move_pct:+.1f}% from spot by expiry)"
            )
        elif r.is_alert:
            lines.append("        >> no liquid call found in the target window")
        lines.append("")

    lines.append("-" * 72)
    lines.append(DISCLAIMER)
    return "\n".join(lines)


def render_json(results: list[ScanResult]) -> str:
    payload = []
    for r in results:
        item = asdict(r)
        if r.call:
            item["call"]["expiry"] = r.call.expiry.isoformat()
        payload.append(item)
    return json.dumps(payload, indent=2, default=str)
