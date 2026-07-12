"""Suggest a call option for a flagged ticker.

Heuristic: expiry closest to target_dte within [min_dte, max_dte], strike
slightly out of the money (otm_pct above spot), with enough open interest
to be tradable. Reports mid price, spread and breakeven so the user can
judge the contract at a glance.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

import pandas as pd

from .data import TickerData


@dataclass
class CallSuggestion:
    contract: str
    expiry: date
    dte: int
    strike: float
    mid: float
    bid: float
    ask: float
    open_interest: int
    breakeven: float
    breakeven_move_pct: float
    cost_per_contract: float


def suggest_call(data: TickerData, cfg: dict) -> CallSuggestion | None:
    candidates = [e for e in data.expiries if cfg["min_dte"] <= e.dte <= cfg["max_dte"]]
    if not candidates:
        # fall back to the furthest expiry we have, if any
        candidates = data.expiries[-1:] if data.expiries else []
    if not candidates:
        return None

    expiry = min(candidates, key=lambda e: abs(e.dte - cfg["target_dte"]))
    spot = data.spot
    target_strike = spot * (1 + cfg["otm_pct"] / 100)

    calls = expiry.calls.copy()
    for col in ("strike", "bid", "ask", "lastPrice"):
        calls[col] = pd.to_numeric(calls[col], errors="coerce")
    calls["openInterest"] = (
        pd.to_numeric(calls["openInterest"], errors="coerce").fillna(0).astype(int)
    )

    liquid = calls[
        (calls["strike"] >= target_strike)
        & (calls["openInterest"] >= cfg["min_open_interest"])
        & (calls["bid"] > 0)
    ].sort_values("strike")
    if liquid.empty:
        # relax the liquidity floor rather than returning nothing
        liquid = calls[(calls["strike"] >= target_strike) & (calls["bid"] > 0)]
        liquid = liquid.sort_values("strike")
    if liquid.empty:
        return None

    row = liquid.iloc[0]
    mid = (row["bid"] + row["ask"]) / 2 if row["ask"] > 0 else row["lastPrice"]
    breakeven = row["strike"] + mid
    return CallSuggestion(
        contract=str(row["contractSymbol"]),
        expiry=expiry.expiry,
        dte=expiry.dte,
        strike=float(row["strike"]),
        mid=float(mid),
        bid=float(row["bid"]),
        ask=float(row["ask"]),
        open_interest=int(row["openInterest"]),
        breakeven=float(breakeven),
        breakeven_move_pct=float((breakeven / spot - 1) * 100),
        cost_per_contract=float(mid * 100),
    )
