"""Unusual options activity: heavy call buying relative to open interest
and to put volume often precedes sharp upside moves.

Uses expiries between min_dte and max_dte from the fetched chains.
"""

from __future__ import annotations

import pandas as pd

from . import SignalResult
from ..data import OptionExpiry


def _total(df: pd.DataFrame, col: str) -> float:
    return float(pd.to_numeric(df[col], errors="coerce").fillna(0).sum())


def evaluate(expiries: list[OptionExpiry], cfg: dict) -> SignalResult:
    result = SignalResult()
    window = [e for e in expiries if cfg["min_dte"] <= e.dte <= cfg["max_dte"]]
    if not window:
        return result

    call_vol = sum(_total(e.calls, "volume") for e in window)
    call_oi = sum(_total(e.calls, "openInterest") for e in window)
    put_vol = sum(_total(e.puts, "volume") for e in window)

    # Fresh positioning: today's call volume large vs existing open interest
    if call_oi > 0:
        vol_oi = call_vol / call_oi
        if vol_oi >= cfg["call_vol_oi_ratio"]:
            result.score += min(50.0, 30 + 20 * (vol_oi - cfg["call_vol_oi_ratio"]))
            result.reasons.append(
                f"call volume is {vol_oi:.0%} of open interest (fresh positioning)"
            )

    # Bullish tilt: calls trading much heavier than puts
    if put_vol > 0:
        cp_ratio = call_vol / put_vol
        if cp_ratio >= cfg["call_put_vol_ratio"]:
            result.score += min(30.0, 15 + 5 * (cp_ratio - cfg["call_put_vol_ratio"]))
            result.reasons.append(f"call/put volume ratio {cp_ratio:.1f}")

    # Hot strikes: individual calls where today's volume dwarfs open interest
    hot = 0
    for e in window:
        calls = e.calls
        vol = pd.to_numeric(calls["volume"], errors="coerce").fillna(0)
        oi = pd.to_numeric(calls["openInterest"], errors="coerce").fillna(0)
        hot += int(((vol >= 500) & (vol > 2 * oi)).sum())
    if hot:
        result.score += min(20.0, 10 + 2 * hot)
        result.reasons.append(f"{hot} strike(s) with volume > 2x open interest")

    result.score = min(result.score, 100.0)
    return result
