"""Technical signals: volume spike, breakout, momentum, RSI, MACD.

Each sub-signal contributes points; the family score is capped at 100.
"""

from __future__ import annotations

import pandas as pd

from . import SignalResult


def rsi(close: pd.Series, period: int = 14) -> pd.Series:
    delta = close.diff()
    gain = delta.clip(lower=0).ewm(alpha=1 / period, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1 / period, adjust=False).mean()
    rs = gain / loss.replace(0, 1e-10)
    return 100 - 100 / (1 + rs)


def macd(close: pd.Series) -> tuple[pd.Series, pd.Series]:
    ema12 = close.ewm(span=12, adjust=False).mean()
    ema26 = close.ewm(span=26, adjust=False).mean()
    macd_line = ema12 - ema26
    signal_line = macd_line.ewm(span=9, adjust=False).mean()
    return macd_line, signal_line


def evaluate(history: pd.DataFrame, cfg: dict) -> SignalResult:
    result = SignalResult()
    close = history["Close"]
    volume = history["Volume"]

    # Volume spike: today's volume vs 20-day average (excluding today)
    avg_vol = volume.iloc[-21:-1].mean()
    if avg_vol > 0:
        ratio = volume.iloc[-1] / avg_vol
        if ratio >= cfg["volume_spike_ratio"]:
            pts = min(35.0, 15 + 10 * (ratio - cfg["volume_spike_ratio"]))
            result.score += pts
            result.reasons.append(f"volume {ratio:.1f}x the 20d average")

    # Breakout: close above the prior N-day high
    lookback = cfg["breakout_lookback"]
    prior_high = history["High"].iloc[-(lookback + 1):-1].max()
    if close.iloc[-1] > prior_high:
        result.score += 25
        result.reasons.append(f"breakout above the {lookback}d high ({prior_high:.2f})")

    # Momentum: 5-day return
    if len(close) > 5:
        ret5 = (close.iloc[-1] / close.iloc[-6] - 1) * 100
        if ret5 >= cfg["momentum_5d_pct"]:
            result.score += min(20.0, 10 + ret5 / 2)
            result.reasons.append(f"+{ret5:.1f}% in 5 days")

    # RSI in the sweet spot: strength without exhaustion
    rsi_now = float(rsi(close).iloc[-1])
    if cfg["rsi_min"] <= rsi_now <= cfg["rsi_max"]:
        result.score += 10
        result.reasons.append(f"RSI {rsi_now:.0f} in momentum zone")

    # MACD bullish crossover within the last 3 sessions
    macd_line, signal_line = macd(close)
    above = macd_line > signal_line
    if bool(above.iloc[-1]) and not above.iloc[-4:-1].all():
        result.score += 10
        result.reasons.append("fresh MACD bullish crossover")

    result.score = min(result.score, 100.0)
    return result
