"""HTTP session for yfinance.

yfinance's default session uses curl_cffi browser impersonation, whose TLS
fingerprint breaks behind TLS-intercepting proxies (corporate proxies, the
Claude Code remote sandbox, ...). We build a plain curl_cffi session with a
browser User-Agent instead, honoring any custom CA bundle from the standard
environment variables.
"""

from __future__ import annotations

import os

from curl_cffi import requests as cffi_requests

_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0 Safari/537.36"
)


def _ca_bundle() -> str | bool:
    for var in ("CURL_CA_BUNDLE", "SSL_CERT_FILE", "REQUESTS_CA_BUNDLE"):
        path = os.environ.get(var)
        if path and os.path.isfile(path):
            return path
    return True


def make_session() -> cffi_requests.Session:
    session = cffi_requests.Session(verify=_ca_bundle())
    session.headers.update({"User-Agent": _UA})
    return session
