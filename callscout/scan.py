"""Scan orchestrator: fetch data, run signals, score, pick calls."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field

from . import signals
from .call_picker import CallSuggestion, suggest_call
from .data import fetch_ticker
from .session import make_session
from .signals import news as news_signal
from .signals import options_flow as flow_signal
from .signals import technical as tech_signal

log = logging.getLogger("callscout")


@dataclass
class ScanResult:
    symbol: str
    spot: float
    score: float
    is_alert: bool
    technical: signals.SignalResult
    options_flow: signals.SignalResult
    news: signals.SignalResult
    call: CallSuggestion | None = None
    reasons: list[str] = field(default_factory=list)


def scan(tickers: list[str], cfg: dict) -> list[ScanResult]:
    session = make_session()
    sig_cfg = cfg["signals"]
    weights = cfg["scoring"]["weights"]
    threshold = cfg["scoring"]["alert_threshold"]

    results: list[ScanResult] = []
    for symbol in tickers:
        log.info("scanning %s ...", symbol)
        data = fetch_ticker(
            symbol,
            session,
            min_dte=sig_cfg["options_flow"]["min_dte"],
            max_dte=sig_cfg["options_flow"]["max_dte"],
            max_news=sig_cfg["news"]["max_items"],
        )
        if data is None:
            continue

        tech = tech_signal.evaluate(data.history, sig_cfg["technical"])
        flow = flow_signal.evaluate(data.expiries, sig_cfg["options_flow"])
        sentiment = news_signal.evaluate(data.news, sig_cfg["news"])

        score = (
            tech.score * weights["technical"]
            + flow.score * weights["options_flow"]
            + sentiment.score * weights["news"]
        )
        is_alert = score >= threshold

        result = ScanResult(
            symbol=symbol,
            spot=data.spot,
            score=round(score, 1),
            is_alert=is_alert,
            technical=tech,
            options_flow=flow,
            news=sentiment,
            reasons=tech.reasons + flow.reasons + sentiment.reasons,
        )
        if is_alert:
            result.call = suggest_call(data, cfg["call_picker"])
        results.append(result)

    results.sort(key=lambda r: r.score, reverse=True)
    return results
