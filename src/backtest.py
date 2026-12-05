"""Historical backtest of the Buffett Score methodology.

See notebooks/backtest_buffett_score.py for the runnable report. Scope
agreed for v1 (grilled and settled before building):

- Free yfinance quarterly financial statements only go back ~1.5 years, far
  too short to be useful. ANNUAL statements go back ~5 fiscal years, so
  those are used instead for the quality/safety/payout factors. Each
  ticker's most recently *filed* annual report as of a given rebalance date
  is used (point-in-time per that company's own fiscal calendar) — no two
  companies necessarily refresh in the same quarter. The value factor still
  updates every quarter regardless, since valuation multiples move with
  price even between filings.
- Today's fixed universe (src.universe.DEFAULT_UNIVERSE) is reused across
  the whole window. Survivorship bias is real and NOT corrected for —
  reconstructing historical index membership isn't available for free.
- Rebalanced quarterly: top-N by BuffettScore, equal-weighted.
- A stock is dropped from a given quarter's ranking (whether a new entry or
  an existing holding) if more than half of any one factor's underlying
  metrics are missing that quarter (the live screener enforces the same
  floor as of its own fix - this used to be a backtest-only safeguard, now
  shared).
- Sector-neutral by default, matching the live screener's default (see
  src.scoring) - but there's no free source of a ticker's *historical*
  point-in-time GICS sector, so today's sector is applied retroactively
  across the whole window. Mostly safe for a ~4yr lookback; a ticker that
  changed sectors (reclassification, business pivot) during the window
  would be scored against the wrong peer group for its earlier quarters.
- Flat transaction cost assumption (no modeled bid-ask/volume slippage),
  applied to that quarter's turnover only.
- Benchmarked against ^SP500TR (S&P 500 Total Return Index, dividends
  reinvested).

This is a research/education tool, not investment advice, and not a
backtest of an executable strategy: no point-in-time universe
reconstruction, no reporting-lag modeling (a company's annual report is
treated as "known" the moment yfinance says it happened, which is
slightly optimistic), no realistic slippage curve.
"""
from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import yfinance as yf

from src.scoring import FACTORS, METRIC_MAP, _payout_sweet_spot_score, _zscore, _zscore_within_groups

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
CACHE_DIR = DATA_DIR / "backtest_cache"
CACHE_TTL_SECONDS = 7 * 24 * 60 * 60  # fundamentals refresh ~quarterly/annually; no need to re-hit Yahoo every run

BENCHMARK_TICKER = "^SP500TR"
LOOKBACK_YEARS = 4
TOP_N = 10
ONE_WAY_COST_BPS = 5  # 5bps per leg = ~10bps round-trip, applied to each quarter's turnover
MIN_FACTOR_COVERAGE = 0.5  # drop a stock from a factor's score if >50% of that factor's metrics are missing
BETA_WINDOW_DAYS = 252
DEFAULT_MAX_WORKERS = 10  # each ticker needs ~5 sequential yfinance calls; sequential across tickers too would be impractical at S&P 500 scale

ANNUAL_INCOME_ROWS = ["Net Income", "Total Revenue", "Gross Profit", "Operating Income", "EBITDA", "EBIT", "Interest Expense"]
ANNUAL_BALANCE_ROWS = [
    "Total Assets", "Stockholders Equity", "Current Assets", "Current Liabilities",
    "Total Debt", "Cash And Cash Equivalents",
]
ANNUAL_CASHFLOW_ROWS = ["Free Cash Flow", "Cash Dividends Paid", "Repurchase Of Capital Stock"]
MIN_EARNINGS_VOLATILITY_YEARS = 3  # need at least 2 YoY growth figures (3 NI data points) for a std dev


# ---------------------------------------------------------------------------
# Raw data fetching (cached — these are slow, many-call network operations)
# ---------------------------------------------------------------------------

def _row(df: pd.DataFrame, label: str) -> pd.Series:
    """A statement row by label, or empty if missing (banks/insurers etc.
    don't report every line item a normal industrial does)."""
    if label in df.index:
        return df.loc[label]
    return pd.Series(dtype=float)


def _cache_path(ticker: str) -> Path:
    safe = ticker.replace("/", "_").replace("^", "_")
    return CACHE_DIR / f"{safe}.pkl"


def _load_from_cache(ticker: str) -> dict[str, Any] | None:
    path = _cache_path(ticker)
    if not path.exists():
        return None
    try:
        payload = pd.read_pickle(path)
    except Exception:
        return None
    if time.time() - payload.get("_fetched_at", 0) > CACHE_TTL_SECONDS:
        return None
    return payload


def _save_to_cache(ticker: str, payload: dict[str, Any]) -> None:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    payload = dict(payload, _fetched_at=time.time())
    pd.to_pickle(payload, _cache_path(ticker))


def fetch_ticker_history(ticker: str, start: str, force_refresh: bool = False) -> dict[str, Any]:
    """Everything needed to reconstruct this ticker's Buffett Score over
    time: annual statement line items, daily price (raw + adjusted), and
    daily shares-outstanding history.

    Returns a dict with keys: fundamentals (DataFrame, indexed by fiscal
    year end), price (DataFrame with Close/Adj Close), shares (Series). Any
    piece that fails to fetch is left as an empty frame/series rather than
    raising, consistent with the live screener's "missing data is normal
    for free sources" handling.
    """
    if not force_refresh:
        cached = _load_from_cache(ticker)
        if cached is not None:
            return cached

    t = yf.Ticker(ticker)

    try:
        income, balance, cashflow = t.income_stmt, t.balance_sheet, t.cashflow
        rows = {}
        for label in ANNUAL_INCOME_ROWS:
            rows[label] = _row(income, label)
        for label in ANNUAL_BALANCE_ROWS:
            rows[label] = _row(balance, label)
        for label in ANNUAL_CASHFLOW_ROWS:
            rows[label] = _row(cashflow, label)
        fundamentals = pd.DataFrame(rows).sort_index()
    except Exception:
        fundamentals = pd.DataFrame()

    try:
        price = t.history(start=start, auto_adjust=False)[["Close", "Adj Close"]]
        if price.empty:
            raise ValueError("empty price history")
        price.index = pd.to_datetime(price.index).tz_localize(None)
    except Exception:
        price = pd.DataFrame(columns=["Close", "Adj Close"], index=pd.DatetimeIndex([]))

    try:
        shares = t.get_shares_full(start=start)
        if shares is None or shares.empty:
            raise ValueError("empty shares history")
        shares.index = pd.to_datetime(shares.index).tz_localize(None)
        shares = shares[~shares.index.duplicated(keep="last")]
    except Exception:
        shares = pd.Series(dtype=float, index=pd.DatetimeIndex([]))

    try:
        # Today's sector, applied retroactively across the whole backtest
        # window - there's no free source of a ticker's *historical*
        # point-in-time GICS sector, so this assumes it hasn't changed.
        # Mostly safe for a ~4yr window; disclosed as a caveat in the report.
        sector = t.info.get("sector")
    except Exception:
        sector = None

    payload = {"fundamentals": fundamentals, "price": price, "shares": shares, "sector": sector}
    _save_to_cache(ticker, payload)
    return payload


def fetch_universe_history(
    tickers: list[str], start: str, force_refresh: bool = False, max_workers: int = DEFAULT_MAX_WORKERS
) -> dict[str, dict]:
    def _one(t: str) -> tuple[str, dict]:
        return t, fetch_ticker_history(t, start, force_refresh=force_refresh)

    results: dict[str, dict] = {}
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        for ticker, history in pool.map(_one, tickers):
            results[ticker] = history
    return results


# ---------------------------------------------------------------------------
# Point-in-time metric reconstruction
# ---------------------------------------------------------------------------

def _clean(x: Any) -> Any:
    """row.get(...) on a financial-statement Series returns NaN (a float,
    truthy in Python) for a genuinely-missing value, not None - every
    "is not None" / truthy check downstream silently treats that as
    present otherwise, leaking NaN into a ratio instead of correctly
    treating it as missing. Normalize at the source instead of chasing
    every call site."""
    if x is None:
        return None
    if isinstance(x, float) and np.isnan(x):
        return None
    return x


def _asof_price_and_shares(price: pd.DataFrame, shares: pd.Series, date: pd.Timestamp) -> tuple[float, float]:
    p = price["Close"][price.index <= date]
    s = shares[shares.index <= date] if len(shares) else pd.Series(dtype=float)
    price_val = float(p.iloc[-1]) if len(p) else np.nan
    shares_val = float(s.iloc[-1]) if len(s) else np.nan
    return price_val, shares_val


def _asof_fundamentals_row(fundamentals: pd.DataFrame, date: pd.Timestamp) -> pd.Series | None:
    if fundamentals.empty:
        return None
    available = fundamentals.index[fundamentals.index <= date]
    if len(available) == 0:
        return None
    asof_date = available.max()
    prior = fundamentals.index[fundamentals.index < asof_date]
    row = fundamentals.loc[asof_date]
    prev_row = fundamentals.loc[prior.max()] if len(prior) else None
    return row, prev_row


def _earnings_volatility_asof(fundamentals: pd.DataFrame, asof_date: pd.Timestamp) -> float | None:
    """Std dev of YoY net income growth across all annual periods on or
    before asof_date - the backtest's point-in-time version of
    src.data_fetch._earnings_volatility, using only years already filed as
    of this particular quarter (not the ticker's full modern history)."""
    if "Net Income" not in fundamentals.columns:
        return None
    available = fundamentals.index[fundamentals.index <= asof_date]
    ni = fundamentals.loc[sorted(available), "Net Income"].dropna()
    ni = ni[ni != 0]
    if len(ni) < MIN_EARNINGS_VOLATILITY_YEARS:
        return None
    growth = ni.pct_change().dropna()  # already chronological (sorted ascending)
    return float(growth.std(ddof=1)) if len(growth) >= 2 else None


def compute_point_in_time_metrics(history: dict[str, dict], rebalance_dates: list[pd.Timestamp]) -> pd.DataFrame:
    """One row per (date, ticker) with the same metric names scoring.py
    already knows how to z-score (METRIC_MAP). beta is left out here and
    filled in separately by compute_rolling_beta, since it needs the whole
    panel of returns at once.
    """
    records = []
    for ticker, h in history.items():
        fundamentals, price, shares = h["fundamentals"], h["price"], h["shares"]
        for date in rebalance_dates:
            asof = _asof_fundamentals_row(fundamentals, date)
            price_val, shares_val = _asof_price_and_shares(price, shares, date)
            market_cap = price_val * shares_val if pd.notna(price_val) and pd.notna(shares_val) else np.nan

            metrics: dict[str, float] = {"ticker": ticker, "date": date, "sector": h.get("sector")}

            if asof is None:
                records.append(metrics)
                continue
            row, prev_row = asof

            ni = _clean(row.get("Net Income"))
            rev = _clean(row.get("Total Revenue"))
            gp = _clean(row.get("Gross Profit"))
            op_inc = _clean(row.get("Operating Income"))
            ebitda = _clean(row.get("EBITDA"))
            assets = _clean(row.get("Total Assets"))
            equity = _clean(row.get("Stockholders Equity"))
            cur_assets = _clean(row.get("Current Assets"))
            cur_liab = _clean(row.get("Current Liabilities"))
            debt = _clean(row.get("Total Debt"))
            cash = _clean(row.get("Cash And Cash Equivalents"))
            fcf = _clean(row.get("Free Cash Flow"))
            div_paid = _clean(row.get("Cash Dividends Paid"))  # reported as a negative outflow
            ebit = _clean(row.get("EBIT"))
            interest_exp = _clean(row.get("Interest Expense"))
            buyback = _clean(row.get("Repurchase Of Capital Stock"))  # reported as a negative outflow, like dividends

            # equity > 0 guard: with negative book equity, ni/equity flips sign (a lossmaking,
            # negative-equity company reads as positively "profitable") - treat as unmeasurable
            # rather than silently wrong, same spirit as the trailingPE > 0 guard below.
            metrics["returnOnEquity"] = ni / equity if ni is not None and equity and equity > 0 else None
            metrics["returnOnAssets"] = ni / assets if ni is not None and assets and assets > 0 else None
            metrics["grossMargins"] = gp / rev if gp is not None and rev else None
            metrics["operatingMargins"] = op_inc / rev if op_inc is not None and rev else None
            metrics["grossProfitability"] = gp / assets if gp is not None and assets else None
            metrics["currentRatio"] = cur_assets / cur_liab if cur_assets is not None and cur_liab else None
            metrics["debtToEquity"] = debt / equity if debt is not None and equity and equity > 0 else None

            if prev_row is not None:
                prev_ni, prev_rev = _clean(prev_row.get("Net Income")), _clean(prev_row.get("Total Revenue"))
                metrics["earningsGrowth"] = (ni / prev_ni - 1) if ni is not None and prev_ni else None
                metrics["revenueGrowth"] = (rev / prev_rev - 1) if rev is not None and prev_rev else None
            else:
                metrics["earningsGrowth"] = None
                metrics["revenueGrowth"] = None

            eps = ni / shares_val if ni is not None and shares_val else None
            bvps = equity / shares_val if equity is not None and shares_val else None
            metrics["trailingPE"] = (price_val / eps) if eps and price_val and eps > 0 else None
            metrics["priceToBook"] = (price_val / bvps) if bvps and price_val and bvps > 0 else None
            if ebitda and debt is not None and cash is not None and ebitda > 0 and market_cap:
                metrics["enterpriseToEbitda"] = (market_cap + debt - cash) / ebitda
            else:
                metrics["enterpriseToEbitda"] = None
            metrics["fcfYield"] = (fcf / market_cap) if fcf is not None and market_cap else None

            div_abs = abs(div_paid) if div_paid is not None else None
            dps = (div_abs / shares_val) if div_abs is not None and shares_val else None
            metrics["dividendYield"] = (dps / price_val) if dps is not None and price_val else None
            metrics["payoutRatio"] = (div_abs / ni) if div_abs is not None and ni else None

            metrics["interestCoverage"] = (ebit / abs(interest_exp)) if ebit is not None and interest_exp else None
            metrics["earningsVolatility"] = _earnings_volatility_asof(fundamentals, date)
            buyback_abs = abs(buyback) if buyback is not None else None
            metrics["buybackYield"] = (buyback_abs / market_cap) if buyback_abs is not None and market_cap else None

            metrics["marketCap"] = market_cap
            records.append(metrics)

    return pd.DataFrame.from_records(records)


def compute_rolling_beta(history: dict[str, dict], benchmark_price: pd.Series, rebalance_dates: list[pd.Timestamp]) -> pd.DataFrame:
    """Trailing ~1y daily-return beta vs the benchmark, as of each rebalance
    date — approximates how yfinance's live `.info['beta']` behaves, since
    there's no free source of a *historical* beta field itself."""
    bench_ret = benchmark_price.pct_change()
    records = []
    for ticker, h in history.items():
        price = h["price"]["Adj Close"] if not h["price"].empty else pd.Series(dtype=float, index=pd.DatetimeIndex([]))
        stock_ret = price.pct_change()
        for date in rebalance_dates:
            window_start = date - pd.Timedelta(days=BETA_WINDOW_DAYS * 1.4)
            s = stock_ret[(stock_ret.index > window_start) & (stock_ret.index <= date)]
            b = bench_ret[(bench_ret.index > window_start) & (bench_ret.index <= date)]
            joined = pd.concat([s, b], axis=1, join="inner").dropna()
            beta = np.nan
            if len(joined) >= 40:
                var = joined.iloc[:, 1].var()
                if var and var > 0:
                    beta = joined.iloc[:, 0].cov(joined.iloc[:, 1]) / var
            records.append({"ticker": ticker, "date": date, "beta": beta})
    return pd.DataFrame.from_records(records)


# ---------------------------------------------------------------------------
# Scoring with a minimum-coverage threshold (stricter than the live screener)
# ---------------------------------------------------------------------------

def score_one_quarter(
    metrics: pd.DataFrame, min_coverage: float = MIN_FACTOR_COVERAGE, sector_neutral: bool = True
) -> pd.DataFrame:
    """metrics: one row per ticker, columns = METRIC_MAP metric names plus
    `sector` (as produced by compute_point_in_time_metrics + compute_rolling_beta
    for a single rebalance date). Returns ticker-indexed factor + BuffettScore
    columns, with a factor forced to NaN for a ticker if more than
    `1 - min_coverage` of that factor's metrics are missing.

    sector_neutral: z-score within each ticker's (today's, applied
    retroactively) sector rather than across the whole quarter's universe -
    matches the live screener's default (src/scoring.py) as of the fix that
    closed the methodology gap between the two.
    """
    df = metrics.set_index("ticker")
    groups = df["sector"].fillna("Unknown") if sector_neutral and "sector" in df.columns else None
    factor_metric_names: dict[str, list[str]] = {f: [] for f in FACTORS}
    for metric, (factor, _) in METRIC_MAP.items():
        factor_metric_names[factor].append(metric)

    factor_scores = pd.DataFrame(index=df.index)
    for factor in FACTORS:
        names = [m for m in factor_metric_names[factor] if m in df.columns]
        if not names:
            factor_scores[f"{factor}_score"] = np.nan
            continue

        parts = []
        for metric in names:
            higher_is_better = METRIC_MAP[metric][1]
            if metric == "payoutRatio":
                z = _payout_sweet_spot_score(df[metric])
            else:
                z = _zscore_within_groups(df[metric], groups) if groups is not None else _zscore(df[metric])
                if higher_is_better is False:
                    z = -z
            parts.append(z.rename(metric))
        combined = pd.concat(parts, axis=1)

        coverage = combined.notna().sum(axis=1) / len(names)
        factor_mean = combined.mean(axis=1, skipna=True)
        factor_scores[f"{factor}_score"] = factor_mean.where(coverage >= min_coverage, np.nan)

    factor_scores["BuffettScore"] = factor_scores[[f"{f}_score" for f in FACTORS]].mean(axis=1, skipna=False)
    return factor_scores


# ---------------------------------------------------------------------------
# Portfolio simulation
# ---------------------------------------------------------------------------

def quarterly_rebalance_dates(start: pd.Timestamp, end: pd.Timestamp) -> list[pd.Timestamp]:
    return list(pd.date_range(start, end, freq="QE"))


def _snap_to_trading_day(date: pd.Timestamp, index: pd.DatetimeIndex) -> pd.Timestamp | None:
    available = index[index <= date]
    return available.max() if len(available) else None


def run_backtest(
    tickers: list[str],
    history: dict[str, dict],
    benchmark_price: pd.Series,
    top_n: int = TOP_N,
    min_coverage: float = MIN_FACTOR_COVERAGE,
    one_way_cost_bps: float = ONE_WAY_COST_BPS,
    sector_neutral: bool = True,
) -> dict[str, Any]:
    all_price_dates = sorted(set().union(*[set(h["price"].index) for h in history.values() if not h["price"].empty]))
    if not all_price_dates:
        raise RuntimeError("No price history fetched for any ticker — check network access.")
    start, end = all_price_dates[0], all_price_dates[-1]

    rebalance_dates = [_snap_to_trading_day(d, pd.DatetimeIndex(all_price_dates)) for d in quarterly_rebalance_dates(start, end)]
    rebalance_dates = sorted({d for d in rebalance_dates if d is not None})

    metrics_panel = compute_point_in_time_metrics(history, rebalance_dates)
    beta_panel = compute_rolling_beta(history, benchmark_price, rebalance_dates)
    metrics_panel = metrics_panel.merge(beta_panel, on=["ticker", "date"], how="left")

    weights_by_date: dict[pd.Timestamp, pd.Series] = {}
    holdings_log: list[dict] = []
    prev_weights = pd.Series(dtype=float)
    quarterly_returns = []
    turnovers = []

    for i, date in enumerate(rebalance_dates):
        quarter_metrics = metrics_panel[metrics_panel["date"] == date]
        scores = score_one_quarter(quarter_metrics, min_coverage=min_coverage, sector_neutral=sector_neutral)
        ranked = scores["BuffettScore"].dropna().sort_values(ascending=False)
        chosen = ranked.head(top_n).index
        new_weights = pd.Series(1.0 / len(chosen), index=chosen) if len(chosen) else pd.Series(dtype=float)
        weights_by_date[date] = new_weights
        holdings_log.append({"date": date, "holdings": list(chosen), "n_scored": len(ranked)})

        all_idx = prev_weights.index.union(new_weights.index)
        turnover = (new_weights.reindex(all_idx, fill_value=0.0) - prev_weights.reindex(all_idx, fill_value=0.0)).abs().sum()
        turnovers.append(turnover)

        if i == 0:
            quarterly_returns.append(0.0)  # no prior position to have earned a return on
        else:
            prev_date = rebalance_dates[i - 1]
            period_return = 0.0
            for ticker, w in prev_weights.items():
                p = history[ticker]["price"]["Adj Close"]
                p_prev = p[p.index <= prev_date]
                p_now = p[p.index <= date]
                if len(p_prev) and len(p_now) and p_prev.iloc[-1] and pd.notna(p_prev.iloc[-1]):
                    ret = p_now.iloc[-1] / p_prev.iloc[-1] - 1
                    period_return += w * ret
            cost = turnover * (one_way_cost_bps / 10_000)
            quarterly_returns.append(period_return - cost)

        prev_weights = new_weights

    nav = (1 + pd.Series(quarterly_returns, index=rebalance_dates)).cumprod()
    return {
        "rebalance_dates": rebalance_dates,
        "nav": nav,
        "quarterly_returns": pd.Series(quarterly_returns, index=rebalance_dates),
        "turnover": pd.Series(turnovers, index=rebalance_dates),
        "holdings_log": holdings_log,
    }


# ---------------------------------------------------------------------------
# Performance reporting
# ---------------------------------------------------------------------------

def benchmark_quarterly_returns(benchmark_price: pd.Series, rebalance_dates: list[pd.Timestamp]) -> pd.Series:
    rets = []
    for i, date in enumerate(rebalance_dates):
        if i == 0:
            rets.append(0.0)
            continue
        prev_date = rebalance_dates[i - 1]
        p_prev = benchmark_price[benchmark_price.index <= prev_date]
        p_now = benchmark_price[benchmark_price.index <= date]
        rets.append(p_now.iloc[-1] / p_prev.iloc[-1] - 1 if len(p_prev) and len(p_now) else np.nan)
    return pd.Series(rets, index=rebalance_dates)


def performance_report(quarterly_returns: pd.Series, benchmark_returns: pd.Series) -> dict[str, float]:
    r = quarterly_returns.iloc[1:]  # drop the first "0.0" placeholder quarter (no position was held yet)
    b = benchmark_returns.iloc[1:]
    n_years = len(r) / 4

    nav = (1 + r).cumprod()
    cagr = nav.iloc[-1] ** (1 / n_years) - 1 if n_years > 0 else np.nan
    vol = r.std() * np.sqrt(4)
    sharpe = (r.mean() * 4) / vol if vol else np.nan
    running_max = nav.cummax()
    max_drawdown = ((nav - running_max) / running_max).min()

    joined = pd.concat([r, b], axis=1).dropna()
    beta = alpha = np.nan
    if len(joined) >= 4:
        var = joined.iloc[:, 1].var()
        if var and var > 0:
            beta = joined.iloc[:, 0].cov(joined.iloc[:, 1]) / var
            alpha_quarterly = joined.iloc[:, 0].mean() - beta * joined.iloc[:, 1].mean()
            alpha = alpha_quarterly * 4  # annualized, simple (not compounded) — a quick estimate, not precise

    bench_nav = (1 + b).cumprod()
    bench_cagr = bench_nav.iloc[-1] ** (1 / n_years) - 1 if n_years > 0 else np.nan

    return {
        "n_quarters": len(r),
        "cagr": cagr,
        "annualized_vol": vol,
        "sharpe": sharpe,
        "max_drawdown": max_drawdown,
        "beta_vs_benchmark": beta,
        "annualized_alpha": alpha,
        "benchmark_cagr": bench_cagr,
    }
