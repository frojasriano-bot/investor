"""Fetches fundamental + price data for tickers via yfinance, with a simple
on-disk cache so repeated dashboard runs don't re-hit Yahoo Finance every time.
"""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

import yfinance as yf

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
CACHE_FILE = DATA_DIR / "fundamentals_cache.json"
CACHE_TTL_SECONDS = 6 * 60 * 60  # 6 hours — fundamentals don't change intraday

# The .info fields we actually use downstream. Keeping an explicit allowlist
# avoids caching huge, mostly-irrelevant payloads for every ticker.
FIELDS = [
    "shortName", "sector", "industry", "marketCap",
    "returnOnEquity", "returnOnAssets", "grossMargins", "operatingMargins",
    "earningsGrowth", "revenueGrowth",
    "debtToEquity", "currentRatio", "beta",
    "trailingPE", "forwardPE", "priceToBook", "enterpriseToEbitda",
    "freeCashflow", "totalCash", "totalDebt",
    "dividendYield", "payoutRatio", "fiveYearAvgDividendYield",
    "totalRevenue", "grossProfits", "totalAssets",
]


def _load_cache() -> dict[str, Any]:
    if CACHE_FILE.exists():
        try:
            return json.loads(CACHE_FILE.read_text())
        except (json.JSONDecodeError, OSError):
            return {}
    return {}


def _save_cache(cache: dict[str, Any]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    CACHE_FILE.write_text(json.dumps(cache, indent=2))


def fetch_fundamentals(tickers: list[str], force_refresh: bool = False) -> dict[str, dict]:
    """Return {ticker: {field: value}} for the given tickers.

    Uses a cached copy (TTL ``CACHE_TTL_SECONDS``) when available, and only
    hits the network for tickers that are missing or stale.
    """
    cache = _load_cache()
    now = time.time()
    results: dict[str, dict] = {}
    to_fetch = []

    for t in tickers:
        entry = cache.get(t)
        if not force_refresh and entry and (now - entry.get("_fetched_at", 0)) < CACHE_TTL_SECONDS:
            results[t] = entry["data"]
        else:
            to_fetch.append(t)

    for t in to_fetch:
        try:
            info = yf.Ticker(t).info
        except Exception as exc:  # noqa: BLE001 - network/3rd-party calls can fail many ways
            results[t] = {"_error": str(exc)}
            continue

        data = {f: info.get(f) for f in FIELDS}
        # gross profitability (Novy-Marx): gross profit / total assets
        gp, ta = data.get("grossProfits"), data.get("totalAssets")
        data["grossProfitability"] = (gp / ta) if gp and ta else None
        # FCF yield: free cash flow / market cap
        fcf, mc = data.get("freeCashflow"), data.get("marketCap")
        data["fcfYield"] = (fcf / mc) if fcf and mc else None

        results[t] = data
        cache[t] = {"_fetched_at": now, "data": data}

    if to_fetch:
        _save_cache(cache)

    return results
