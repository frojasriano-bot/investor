"""Simulates a hypothetical investor who actually acts on the suggestion
journal over time - fully rebalancing into an equal-weight basket of
whatever was logged on each distinct date, holding between log dates, and
tracking a fake portfolio balance against a buy-and-hold S&P 500
benchmark starting from the same date and capital.

This is a SIMULATION for illustration, not a real portfolio: no
transaction costs, no slippage, no tax, no partial-share rounding, and it
assumes the investor could and did buy at that day's closing price.
Separate from src/journal.py's own per-ticker since-logged return
tracking - this one actually compounds a running balance through
multiple rebalances, which is what lets you ask "what would $10,000 be
worth today" rather than "how did each individual pick do."
"""
from __future__ import annotations

from typing import Any, Callable

import pandas as pd
import yfinance as yf

DEFAULT_INITIAL_CAPITAL = 10_000.0
BENCHMARK_TICKER = "^SP500TR"


def _price_asof(series: pd.Series, date: pd.Timestamp) -> float | None:
    s = series[series.index <= date]
    return float(s.iloc[-1]) if len(s) else None


def simulate_paper_investor(
    journal: pd.DataFrame,
    initial_capital: float = DEFAULT_INITIAL_CAPITAL,
    benchmark_ticker: str = BENCHMARK_TICKER,
    price_fetcher: Callable[[str], Any] | None = None,
    now: pd.Timestamp | None = None,
) -> dict[str, Any]:
    """journal: a suggestion journal (src.journal.load_journal() output, or
    any DataFrame with at least [date, ticker] columns). Groups by distinct
    log date, fully rebalances into an equal-weight basket of that date's
    tickers at each transition (liquidate-and-rebuy, no costs modeled),
    and marks the resulting position to market through `now` (defaults to
    the real current time).

    price_fetcher: optional override of `lambda ticker: yf.Ticker(ticker)`,
    for tests - avoids hitting the network with a real yfinance call.

    Returns a dict with: history (DataFrame of portfolio value at each
    rebalance + today), initial_capital, final_value, total_return,
    benchmark_final_value, benchmark_total_return, n_rebalances. Raises
    ValueError if the journal is empty.
    """
    if journal.empty:
        raise ValueError("journal is empty - nothing to simulate")

    get_ticker = price_fetcher or (lambda t: yf.Ticker(t))
    now = now or pd.Timestamp.now()

    log_dates = sorted(pd.Timestamp(d) for d in journal["date"].unique())
    tickers_by_date = {d: journal.loc[journal["date"] == d, "ticker"].tolist() for d in log_dates}
    all_tickers = sorted(journal["ticker"].unique())

    price_cache: dict[str, pd.Series] = {}
    for ticker in all_tickers:
        try:
            p = get_ticker(ticker).history(start=log_dates[0], auto_adjust=False)["Adj Close"]
            if p.empty:
                raise ValueError("empty price history")
            p.index = pd.to_datetime(p.index).tz_localize(None)
        except Exception:
            p = pd.Series(dtype=float, index=pd.DatetimeIndex([]))
        price_cache[ticker] = p

    try:
        bench_price = get_ticker(benchmark_ticker).history(start=log_dates[0], auto_adjust=False)["Adj Close"]
        if bench_price.empty:
            raise ValueError("empty benchmark price history")
        bench_price.index = pd.to_datetime(bench_price.index).tz_localize(None)
    except Exception:
        bench_price = pd.Series(dtype=float, index=pd.DatetimeIndex([]))

    history_rows = []
    cash_value = initial_capital
    shares_held: dict[str, float] = {}

    for date in log_dates:
        if shares_held:  # mark yesterday's holdings to market as of today, then liquidate to cash
            cash_value = sum(
                shares * (_price_asof(price_cache[t], date) or 0.0) for t, shares in shares_held.items()
            )

        tickers_today = [
            t for t in tickers_by_date[date]
            if _price_asof(price_cache.get(t, pd.Series(dtype=float, index=pd.DatetimeIndex([]))), date)
        ]
        if tickers_today:
            per_ticker_cash = cash_value / len(tickers_today)
            shares_held = {t: per_ticker_cash / _price_asof(price_cache[t], date) for t in tickers_today}
        else:
            shares_held = {}  # nothing usable logged that day - stay in cash until the next rebalance

        history_rows.append({"date": date, "portfolio_value": cash_value, "holdings": list(shares_held.keys())})

    final_value = (
        sum(shares * (_price_asof(price_cache[t], now) or 0.0) for t, shares in shares_held.items())
        if shares_held else cash_value
    )
    history_rows.append({"date": now, "portfolio_value": final_value, "holdings": list(shares_held.keys())})

    bench_start = _price_asof(bench_price, log_dates[0])
    bench_now = _price_asof(bench_price, now)
    benchmark_final_value = initial_capital * (bench_now / bench_start) if bench_start and bench_now else None

    return {
        "history": pd.DataFrame(history_rows),
        "initial_capital": initial_capital,
        "final_value": final_value,
        "total_return": (final_value / initial_capital - 1),
        "benchmark_final_value": benchmark_final_value,
        "benchmark_total_return": (benchmark_final_value / initial_capital - 1) if benchmark_final_value else None,
        "n_rebalances": len(log_dates),
    }
