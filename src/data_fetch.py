"""Fetches fundamental + price data for tickers via yfinance, with a simple
on-disk cache so repeated dashboard runs don't re-hit Yahoo Finance every time.
"""
from __future__ import annotations

import json
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import yfinance as yf

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
CACHE_FILE = DATA_DIR / "fundamentals_cache.json"
CACHE_TTL_SECONDS = 6 * 60 * 60  # 6 hours — fundamentals don't change intraday
DEFAULT_MAX_WORKERS = 10  # yfinance calls are I/O-bound; sequential fetching ~500 tickers is impractically slow

# The .info fields we actually use downstream. Keeping an explicit allowlist
# avoids caching huge, mostly-irrelevant payloads for every ticker.
FIELDS = [
    "shortName", "sector", "industry", "marketCap", "currentPrice",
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


def _fetch_one(ticker: str) -> tuple[str, dict]:
    try:
        info = yf.Ticker(ticker).info
    except Exception as exc:  # noqa: BLE001 - network/3rd-party calls can fail many ways
        return ticker, {"_error": str(exc)}

    data = {f: info.get(f) for f in FIELDS}
    # gross profitability (Novy-Marx): gross profit / total assets
    gp, ta = data.get("grossProfits"), data.get("totalAssets")
    data["grossProfitability"] = (gp / ta) if gp and ta else None
    # FCF yield: free cash flow / market cap
    fcf, mc = data.get("freeCashflow"), data.get("marketCap")
    data["fcfYield"] = (fcf / mc) if fcf and mc else None
    return ticker, data


def fetch_fundamentals(
    tickers: list[str], force_refresh: bool = False, max_workers: int = DEFAULT_MAX_WORKERS
) -> dict[str, dict]:
    """Return {ticker: {field: value}} for the given tickers.

    Uses a cached copy (TTL ``CACHE_TTL_SECONDS``) when available, and only
    hits the network for tickers that are missing or stale — concurrently,
    since each yfinance call is a separate I/O-bound network request and a
    universe the size of the S&P 500 would otherwise take many minutes
    fetched one ticker at a time.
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

    if to_fetch:
        with ThreadPoolExecutor(max_workers=max_workers) as pool:
            for ticker, data in pool.map(_fetch_one, to_fetch):
                results[ticker] = data
                cache[ticker] = {"_fetched_at": now, "data": data}
        _save_cache(cache)

    return results
