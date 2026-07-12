"""Load and validate config.yaml."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

DEFAULT_CONFIG_PATH = Path(__file__).resolve().parent.parent / "config.yaml"


def load_config(path: str | Path | None = None) -> dict[str, Any]:
    cfg_path = Path(path) if path else DEFAULT_CONFIG_PATH
    with open(cfg_path, encoding="utf-8") as fh:
        cfg = yaml.safe_load(fh)

    weights = cfg["scoring"]["weights"]
    total = sum(weights.values())
    if abs(total - 1.0) > 1e-6:
        raise ValueError(f"scoring.weights must sum to 1.0 (got {total})")
    return cfg


def resolve_universe(
    cfg: dict[str, Any],
    sector: str | None = None,
    tickers: str | None = None,
) -> tuple[str, list[str]]:
    """Return (label, tickers) for the requested universe.

    Priority: explicit --tickers, then --sector preset, then the watchlist.
    """
    if tickers:
        symbols = [t.strip().upper() for t in tickers.split(",") if t.strip()]
        return "custom", symbols
    if sector:
        sectors = cfg.get("sectors", {})
        if sector not in sectors:
            available = ", ".join(sorted(sectors))
            raise KeyError(f"Unknown sector '{sector}'. Available: {available}")
        return sector, [t.upper() for t in sectors[sector]]
    return "watchlist", [t.upper() for t in cfg.get("watchlist", [])]
