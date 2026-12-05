"""Journal of past screener suggestions, so you can see how they actually
played out rather than only ever looking at today's ranking.

Each time you choose to log a run, the current top-N tickers are appended
to data/suggestion_journal.csv with the date, their scores, and the price
at that moment. evaluate_journal() later looks up what each ticker (and
the S&P 500) has done *since* its logged date, and reports both.

This is a research/education tool. Tracking what the screener suggested is
not the same as tracking a real portfolio — nothing here accounts for
whether you actually bought anything, at what size, or with what costs.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import yfinance as yf

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
JOURNAL_FILE = DATA_DIR / "suggestion_journal.csv"
BENCHMARK_TICKER = "^SP500TR"

JOURNAL_COLUMNS = [
    "date", "ticker", "shortName", "sector", "BuffettScore",
    "quality_score", "safety_score", "value_score", "payout_score", "price_at_log",
]


def load_journal() -> pd.DataFrame:
    if not JOURNAL_FILE.exists():
        return pd.DataFrame(columns=JOURNAL_COLUMNS)
    return pd.read_csv(JOURNAL_FILE, parse_dates=["date"])


def log_suggestions(scored: pd.DataFrame, top_n: int) -> int:
    """Append today's top-N suggestions (by BuffettScore) to the journal.

    Re-logging the same ticker on the same calendar date is a no-op (so
    clicking the log button twice in one day doesn't create duplicate
    entries). Returns how many *new* rows were written.
    """
    today = pd.Timestamp.now().normalize()
    top = scored.dropna(subset=["BuffettScore"]).sort_values("BuffettScore", ascending=False).head(top_n)

    new_rows = pd.DataFrame([
        {
            "date": today,
            "ticker": ticker,
            "shortName": row.get("shortName"),
            "sector": row.get("sector"),
            "BuffettScore": row.get("BuffettScore"),
            "quality_score": row.get("quality_score"),
            "safety_score": row.get("safety_score"),
            "value_score": row.get("value_score"),
            "payout_score": row.get("payout_score"),
            "price_at_log": row.get("currentPrice"),
        }
        for ticker, row in top.iterrows()
    ], columns=JOURNAL_COLUMNS)

    existing = load_journal()
    if not existing.empty:
        already_logged = set(zip(existing["date"].dt.normalize(), existing["ticker"]))
        new_rows = new_rows[~new_rows.apply(lambda r: (r["date"], r["ticker"]) in already_logged, axis=1)]

    combined = pd.concat([existing, new_rows], ignore_index=True)
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    combined.to_csv(JOURNAL_FILE, index=False)
    return len(new_rows)


def evaluate_journal(journal: pd.DataFrame, benchmark_ticker: str = BENCHMARK_TICKER) -> pd.DataFrame:
    """For every logged suggestion, fetch what's happened to its price
    (and the benchmark's) since its logged date, up to now.

    Both the stock and benchmark return are computed from the same daily
    adjusted-close series (not the live quote stored at logging time) so
    they're on a consistent basis with each other.
    """
    if journal.empty:
        return journal.assign(
            current_price=pd.Series(dtype=float), return_since_logged=pd.Series(dtype=float),
            benchmark_return=pd.Series(dtype=float), excess_return=pd.Series(dtype=float),
            days_held=pd.Series(dtype=int),
        )

    min_date = journal["date"].min()
    try:
        benchmark_price = yf.Ticker(benchmark_ticker).history(start=min_date, auto_adjust=False)["Adj Close"]
        benchmark_price.index = pd.to_datetime(benchmark_price.index).tz_localize(None)
    except Exception:
        benchmark_price = pd.Series(dtype=float)

    # Fetch each ticker's price history once, starting from the *earliest*
    # date it was ever logged - a ticker can be logged on several different
    # dates across runs, and fetching per-row (keyed only by ticker) would
    # silently truncate an earlier row's history if a later-dated row for
    # the same ticker happened to be processed first.
    earliest_by_ticker = journal.groupby("ticker")["date"].min()
    price_cache: dict[str, pd.Series] = {}
    for ticker, earliest_date in earliest_by_ticker.items():
        try:
            p = yf.Ticker(ticker).history(start=earliest_date, auto_adjust=False)["Adj Close"]
            p.index = pd.to_datetime(p.index).tz_localize(None)
        except Exception:
            p = pd.Series(dtype=float)
        price_cache[ticker] = p

    out_rows = []
    now = pd.Timestamp.now()

    for _, row in journal.iterrows():
        ticker, log_date = row["ticker"], pd.Timestamp(row["date"])
        p = price_cache[ticker][price_cache[ticker].index >= log_date]
        b = benchmark_price[benchmark_price.index >= log_date] if len(benchmark_price) else pd.Series(dtype=float)

        stock_return = (p.iloc[-1] / p.iloc[0] - 1) if len(p) >= 2 else None
        bench_return = (b.iloc[-1] / b.iloc[0] - 1) if len(b) >= 2 else None
        excess = (stock_return - bench_return) if stock_return is not None and bench_return is not None else None

        out_rows.append({
            **row.to_dict(),
            "current_price": p.iloc[-1] if len(p) else None,
            "return_since_logged": stock_return,
            "benchmark_return": bench_return,
            "excess_return": excess,
            "days_held": (now - log_date).days,
        })

    return pd.DataFrame(out_rows)


def summarize(evaluated: pd.DataFrame) -> dict[str, float | int]:
    """Headline stats across every logged suggestion with a resolvable
    return (i.e. at least one trading day has passed since it was logged).
    """
    valid = evaluated.dropna(subset=["return_since_logged", "benchmark_return"])
    if valid.empty:
        return {"n": 0}
    return {
        "n": len(valid),
        "win_rate": (valid["return_since_logged"] > valid["benchmark_return"]).mean(),
        "avg_return": valid["return_since_logged"].mean(),
        "avg_benchmark_return": valid["benchmark_return"].mean(),
        "avg_excess_return": valid["excess_return"].mean(),
    }
