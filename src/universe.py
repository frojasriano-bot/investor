"""Default stock universe for the screener, plus an optional full S&P 500
universe for users who want broader (slower) coverage.

DEFAULT_UNIVERSE is a deliberately small, diversified set of large/mid-cap
US stocks spanning multiple sectors, so a default run is fast and doesn't
hammer the free Yahoo Finance endpoint. Users can pass their own ticker
list in the dashboard instead, or opt into fetch_sp500_tickers() below.
"""
from __future__ import annotations

import io
import json
import time
from pathlib import Path

import pandas as pd
import requests

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
SP500_CACHE_FILE = DATA_DIR / "sp500_constituents_cache.json"
SP500_CACHE_TTL_SECONDS = 24 * 60 * 60  # index membership rarely changes; daily is plenty
SP500_WIKIPEDIA_URL = "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies"

DEFAULT_UNIVERSE = [
    # Mega-cap tech / platform
    "AAPL", "MSFT", "GOOGL", "META", "AMZN", "NVDA", "AVGO", "CRM", "ORCL", "ADBE",
    # Consumer staples / defensive
    "KO", "PG", "PEP", "WMT", "COST", "CL", "MDLZ", "KMB",
    # Healthcare
    "JNJ", "UNH", "LLY", "ABBV", "MRK", "PFE", "ABT", "TMO",
    # Financials / insurance (Buffett's own favorite sector)
    "BRK-B", "V", "MA", "JPM", "BAC", "AXP", "MMC", "PGR", "TRV",
    # Industrials
    "HON", "UNP", "CAT", "DE", "GE", "LMT",
    # Energy
    "XOM", "CVX", "OXY",
    # Consumer discretionary
    "MCD", "SBUX", "HD", "LOW", "NKE", "TJX",
    # Telecom / media
    "DIS", "CMCSA", "VZ", "T",
]


def fetch_sp500_tickers(force_refresh: bool = False) -> list[str]:
    """The current S&P 500 constituent list, scraped from Wikipedia (the
    standard free source — there's no official free API for index
    membership) and cached for a day. Tickers are normalized to the
    dotted-vs-hyphenated form yfinance expects (e.g. "BRK.B" -> "BRK-B").

    Raises RuntimeError with a readable message if the scrape fails and no
    usable cache exists, so callers (the dashboard) can show it rather than
    a raw traceback.
    """
    if not force_refresh and SP500_CACHE_FILE.exists():
        try:
            cached = json.loads(SP500_CACHE_FILE.read_text())
            if time.time() - cached.get("_fetched_at", 0) < SP500_CACHE_TTL_SECONDS:
                return cached["tickers"]
        except (json.JSONDecodeError, OSError):
            pass

    try:
        resp = requests.get(
            SP500_WIKIPEDIA_URL,
            headers={"User-Agent": "Mozilla/5.0 (compatible; buffett-alpha-bot research tool)"},
            timeout=15,
        )
        resp.raise_for_status()
        table = pd.read_html(io.StringIO(resp.text))[0]
        tickers = sorted({sym.strip().upper().replace(".", "-") for sym in table["Symbol"]})
        if len(tickers) < 400:  # Wikipedia's table structure changed or scrape returned junk
            raise ValueError(f"only parsed {len(tickers)} tickers, expected ~500")
    except Exception as exc:
        if SP500_CACHE_FILE.exists():
            cached = json.loads(SP500_CACHE_FILE.read_text())
            return cached["tickers"]
        raise RuntimeError(f"Couldn't fetch the S&P 500 constituent list from Wikipedia: {exc}") from exc

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    SP500_CACHE_FILE.write_text(json.dumps({"_fetched_at": time.time(), "tickers": tickers}))
    return tickers
