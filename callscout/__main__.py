"""CLI entry point.

    python -m callscout scan                       # scan the watchlist
    python -m callscout scan --sector semiconductors
    python -m callscout scan --tickers NVDA,AMD,PLTR
    python -m callscout sectors                    # list sector presets
"""

from __future__ import annotations

import argparse
import logging
import sys

from .config import load_config, resolve_universe
from .report import render, render_json
from .scan import scan


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="callscout")
    parser.add_argument("--config", help="path to config.yaml", default=None)
    sub = parser.add_subparsers(dest="command", required=True)

    scan_p = sub.add_parser("scan", help="run the screener")
    scan_p.add_argument("--sector", help="scan a sector preset from config.yaml")
    scan_p.add_argument("--tickers", help="comma-separated tickers, e.g. NVDA,AMD")
    scan_p.add_argument("--min-score", type=float, default=0,
                        help="hide results below this score")
    scan_p.add_argument("--json", action="store_true", help="emit JSON instead of text")
    scan_p.add_argument("-v", "--verbose", action="store_true")

    sub.add_parser("sectors", help="list available sector presets")

    args = parser.parse_args(argv)
    cfg = load_config(args.config)

    if args.command == "sectors":
        for name, tickers in cfg.get("sectors", {}).items():
            print(f"{name:<16} {', '.join(tickers)}")
        return 0

    logging.basicConfig(
        level=logging.INFO if args.verbose else logging.WARNING,
        format="%(levelname)s %(message)s",
    )

    try:
        label, tickers = resolve_universe(cfg, sector=args.sector, tickers=args.tickers)
    except KeyError as exc:
        print(exc.args[0], file=sys.stderr)
        return 2
    if not tickers:
        print("Universe is empty — add tickers to config.yaml.", file=sys.stderr)
        return 2

    results = scan(tickers, cfg)
    if args.json:
        print(render_json(results))
    else:
        print(render(results, label, min_score=args.min_score))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
