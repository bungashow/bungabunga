"""Backtest the technical signal family on historical daily data.

For every historical day we compute the technical score exactly as the live
scanner does (same code path), then look at what the stock actually did over
the following `horizon` sessions. Comparing signal days against all days
answers the only question that matters: does the signal beat the baseline?

Only the technical family is backtestable with free Yahoo data — historical
option chains and news archives require the paid/collected sources described
in the README.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass

import pandas as pd
import yfinance as yf

from .session import make_session
from .signals import technical as tech_signal

log = logging.getLogger("callscout")

WARMUP_DAYS = 60  # sessions needed before indicators are meaningful


@dataclass
class TickerStats:
    symbol: str
    days_evaluated: int
    signal_days: int
    signal_hits: int          # signal days where max gain >= target within horizon
    baseline_hits: int        # same count over all evaluated days
    signal_ret_sum: float     # sum of horizon-end returns on signal days (pct)
    baseline_ret_sum: float
    signal_max_gain_sum: float

    @property
    def hit_rate(self) -> float | None:
        return self.signal_hits / self.signal_days if self.signal_days else None

    @property
    def baseline_hit_rate(self) -> float:
        return self.baseline_hits / self.days_evaluated if self.days_evaluated else 0.0


def backtest_ticker(
    symbol: str,
    session,
    cfg: dict,
    years: int,
    horizon: int,
    target_pct: float,
    min_score: float,
) -> TickerStats | None:
    try:
        history = yf.Ticker(symbol, session=session).history(
            period=f"{years}y", auto_adjust=True
        )
    except Exception as exc:
        log.warning("%s: history failed (%s)", symbol, exc)
        return None
    if history is None or len(history) < WARMUP_DAYS + horizon + 10:
        log.warning("%s: not enough history for a %dy backtest, skipping", symbol, years)
        return None

    close = history["Close"]
    stats = TickerStats(symbol, 0, 0, 0, 0, 0.0, 0.0, 0.0)
    tech_cfg = cfg["signals"]["technical"]

    for i in range(WARMUP_DAYS, len(history) - horizon):
        window = history.iloc[: i + 1]
        forward = close.iloc[i + 1 : i + 1 + horizon]
        entry = close.iloc[i]
        max_gain = (forward.max() / entry - 1) * 100
        end_ret = (forward.iloc[-1] / entry - 1) * 100
        hit = max_gain >= target_pct

        stats.days_evaluated += 1
        stats.baseline_hits += int(hit)
        stats.baseline_ret_sum += end_ret

        score = tech_signal.evaluate(window, tech_cfg).score
        if score >= min_score:
            stats.signal_days += 1
            stats.signal_hits += int(hit)
            stats.signal_ret_sum += end_ret
            stats.signal_max_gain_sum += max_gain

    return stats


def run_backtest(
    tickers: list[str],
    cfg: dict,
    years: int = 2,
    horizon: int = 30,
    target_pct: float = 5.0,
    min_score: float = 50.0,
) -> list[TickerStats]:
    session = make_session()
    results = []
    for symbol in tickers:
        log.info("backtesting %s ...", symbol)
        stats = backtest_ticker(
            symbol, session, cfg, years, horizon, target_pct, min_score
        )
        if stats:
            results.append(stats)
    return results


def render_backtest(
    results: list[TickerStats],
    years: int,
    horizon: int,
    target_pct: float,
    min_score: float,
) -> str:
    lines = [
        f"CallScout backtest — technical signals only, last {years}y",
        f"signal day = technical score >= {min_score:g}   |   "
        f"hit = close gains >= +{target_pct:g}% within {horizon} sessions",
        "=" * 78,
        f"{'ticker':<8}{'signals':>8}{'hit':>7}{'base':>7}{'edge':>7}"
        f"{'ret':>9}{'base ret':>10}{'max gain':>10}",
        "-" * 78,
    ]

    tot = TickerStats("TOTAL", 0, 0, 0, 0, 0.0, 0.0, 0.0)
    for s in results:
        tot.days_evaluated += s.days_evaluated
        tot.signal_days += s.signal_days
        tot.signal_hits += s.signal_hits
        tot.baseline_hits += s.baseline_hits
        tot.signal_ret_sum += s.signal_ret_sum
        tot.baseline_ret_sum += s.baseline_ret_sum
        tot.signal_max_gain_sum += s.signal_max_gain_sum

    for s in [*results, tot]:
        if s.signal_days:
            hit = f"{s.hit_rate:.0%}"
            edge = f"{(s.hit_rate - s.baseline_hit_rate) * 100:+.0f}pp"
            avg_gain = f"{s.signal_max_gain_sum / s.signal_days:+.1f}%"
            avg_ret = f"{s.signal_ret_sum / s.signal_days:+.1f}%"
        else:
            hit, edge, avg_gain, avg_ret = "-", "-", "-", "-"
        base = f"{s.baseline_hit_rate:.0%}"
        base_ret = (
            f"{s.baseline_ret_sum / s.days_evaluated:+.1f}%"
            if s.days_evaluated else "-"
        )
        marker = "-" * 78 + "\n" if s is tot else ""
        lines.append(
            f"{marker}{s.symbol:<8}{s.signal_days:>8}{hit:>7}{base:>7}{edge:>7}"
            f"{avg_ret:>9}{base_ret:>10}{avg_gain:>10}"
        )

    lines += [
        "=" * 78,
        "How to read this: 'hit'/'ret' are the hit rate and average forward return",
        "AFTER a signal day; 'base'/'base ret' are the same measured on EVERY day.",
        "A positive edge and ret > base ret mean the signal beats buying at random",
        "— that, not any single trade, is what validates the screener. Past",
        "performance does not guarantee future results.",
    ]
    return "\n".join(lines)
