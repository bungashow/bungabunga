"""Market data fetching via yfinance: prices, option chains, news."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import date, datetime

import pandas as pd
import yfinance as yf

log = logging.getLogger("callscout")


@dataclass
class OptionExpiry:
    expiry: date
    dte: int
    calls: pd.DataFrame
    puts: pd.DataFrame


@dataclass
class TickerData:
    symbol: str
    history: pd.DataFrame                      # ~6 months of daily OHLCV
    expiries: list[OptionExpiry] = field(default_factory=list)
    news: list[dict] = field(default_factory=list)

    @property
    def spot(self) -> float:
        return float(self.history["Close"].iloc[-1])


def fetch_ticker(
    symbol: str,
    session,
    min_dte: int,
    max_dte: int,
    max_news: int = 10,
) -> TickerData | None:
    """Fetch everything the signals need for one symbol.

    Returns None when price history is unavailable (bad ticker / network).
    Options and news failures degrade gracefully to empty data.
    """
    ticker = yf.Ticker(symbol, session=session)

    try:
        history = ticker.history(period="6mo", auto_adjust=True)
    except Exception as exc:
        log.warning("%s: price history failed (%s)", symbol, exc)
        return None
    if history is None or len(history) < 30:
        log.warning("%s: not enough price history, skipping", symbol)
        return None

    data = TickerData(symbol=symbol, history=history)

    today = datetime.now().date()
    try:
        for expiry_str in ticker.options:
            expiry = datetime.strptime(expiry_str, "%Y-%m-%d").date()
            dte = (expiry - today).days
            if dte < min_dte:
                continue
            if dte > max(max_dte, 60):  # keep up to 60 DTE for the call picker
                break
            chain = ticker.option_chain(expiry_str)
            data.expiries.append(
                OptionExpiry(expiry=expiry, dte=dte, calls=chain.calls, puts=chain.puts)
            )
    except Exception as exc:
        log.warning("%s: option chain failed (%s)", symbol, exc)

    try:
        data.news = ticker.news[:max_news] or []
    except Exception as exc:
        log.warning("%s: news failed (%s)", symbol, exc)

    return data
