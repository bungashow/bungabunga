"""News sentiment from Yahoo Finance headlines.

Lightweight lexicon-based scoring — no ML dependency. Headlines are short
and finance-specific, so a curated keyword list performs reasonably well
for a screener whose job is only to nudge the ranking.
"""

from __future__ import annotations

from . import SignalResult

POSITIVE = {
    "beat", "beats", "surge", "surges", "soar", "soars", "rally", "rallies",
    "record", "upgrade", "upgraded", "outperform", "buy", "breakthrough",
    "approval", "approved", "wins", "win", "contract", "partnership", "deal",
    "raises", "raised", "guidance", "strong", "growth", "bullish", "jump",
    "jumps", "expands", "expansion", "milestone", "boost", "boosts", "tops",
}
NEGATIVE = {
    "miss", "misses", "plunge", "plunges", "sink", "sinks", "fall", "falls",
    "drop", "drops", "downgrade", "downgraded", "underperform", "sell",
    "lawsuit", "probe", "investigation", "recall", "cuts", "cut", "warns",
    "warning", "weak", "bearish", "layoffs", "delay", "delays", "halts",
    "fraud", "sec", "fine", "fined", "slump", "slumps", "crash",
}


def _headline(item: dict) -> str:
    # yfinance changed its news schema: new items nest under "content".
    content = item.get("content", item)
    return content.get("title") or ""


def evaluate(news: list[dict], cfg: dict) -> SignalResult:
    result = SignalResult()
    if not news:
        return result

    pos_hits: list[str] = []
    neg_hits: list[str] = []
    for item in news[: cfg["max_items"]]:
        words = {w.strip(".,:;!?()'\"").lower() for w in _headline(item).split()}
        if words & POSITIVE:
            pos_hits.append(_headline(item))
        if words & NEGATIVE:
            neg_hits.append(_headline(item))

    net = len(pos_hits) - len(neg_hits)
    if net > 0:
        result.score = min(100.0, 40 + 20 * net)
        result.reasons.append(
            f"{len(pos_hits)} positive vs {len(neg_hits)} negative headlines"
        )
        result.reasons.append(f'e.g. "{pos_hits[0][:90]}"')
    elif net < 0:
        result.reasons.append(
            f"news skews negative ({len(neg_hits)} negative headlines)"
        )

    return result
