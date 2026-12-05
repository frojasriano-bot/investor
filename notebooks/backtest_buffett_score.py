"""Backtest the Buffett Score methodology over the free historical data
yfinance exposes, and compare it against the S&P 500 total return index.

Run with:  python notebooks/backtest_buffett_score.py [--tickers AAPL,MSFT,...] [--sp500] [--refresh]

See src/backtest.py for the full methodology writeup and its caveats.
This is a research/education tool — NOT investment advice, and NOT a
backtest of an executable trading strategy.
"""
import argparse
import sys
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.backtest import (
    BENCHMARK_TICKER,
    LOOKBACK_YEARS,
    MIN_FACTOR_COVERAGE,
    ONE_WAY_COST_BPS,
    TOP_N,
    benchmark_quarterly_returns,
    fetch_universe_history,
    performance_report,
    run_backtest,
)
from src.factors import fetch_monthly_factors, multi_factor_alpha, quarterly_factor_returns
from src.universe import DEFAULT_UNIVERSE, fetch_sp500_tickers

import yfinance as yf


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--tickers", type=str, default=None, help="Comma-separated override of the default universe")
    parser.add_argument("--sp500", action="store_true", help="Use the full S&P 500 instead of the default 54-stock universe")
    parser.add_argument("--refresh", action="store_true", help="Bypass the backtest data cache")
    parser.add_argument("--max-workers", type=int, default=10, help="Concurrent yfinance fetch threads")
    parser.add_argument("--no-sector-neutral", action="store_true", help="Use universe-wide scoring instead of sector-neutral (old behavior, for comparison)")
    args = parser.parse_args()

    if args.tickers:
        tickers = [t.strip().upper() for t in args.tickers.split(",")]
    elif args.sp500:
        tickers = fetch_sp500_tickers()
    else:
        tickers = DEFAULT_UNIVERSE
    start = (datetime.now() - timedelta(days=365 * LOOKBACK_YEARS)).strftime("%Y-%m-%d")

    print(f"Fetching {len(tickers)} tickers' annual fundamentals, prices, and shares history since {start}...")
    print("(cached for 7 days after first run - this is the slow part)")
    history = fetch_universe_history(tickers, start=start, force_refresh=args.refresh, max_workers=args.max_workers)

    n_ok = sum(1 for h in history.values() if not h["price"].empty)
    print(f"Got price history for {n_ok}/{len(tickers)} tickers.\n")
    if n_ok < len(tickers) * 0.5:
        print(
            f"WARNING: only {n_ok}/{len(tickers)} tickers returned price history - "
            "this usually means Yahoo Finance is rate-limiting this connection. "
            "Results below may be unreliable; consider re-running later.\n"
        )

    try:
        benchmark_price = yf.Ticker(BENCHMARK_TICKER).history(start=start, auto_adjust=False)["Adj Close"]
        if benchmark_price.empty:
            raise ValueError("empty benchmark price history")
        benchmark_price.index = pd.to_datetime(benchmark_price.index).tz_localize(None)
    except Exception as exc:
        sys.exit(f"Couldn't fetch the benchmark ({BENCHMARK_TICKER}) price history, aborting: {exc}")

    result = run_backtest(
        tickers, history, benchmark_price, top_n=TOP_N, min_coverage=MIN_FACTOR_COVERAGE,
        one_way_cost_bps=ONE_WAY_COST_BPS, sector_neutral=not args.no_sector_neutral,
    )
    bench_returns = benchmark_quarterly_returns(benchmark_price, result["rebalance_dates"])
    report = performance_report(result["quarterly_returns"], bench_returns)

    print("=" * 72)
    print("QUARTERLY HOLDINGS (top-N by BuffettScore, equal-weighted)")
    print("=" * 72)
    for entry in result["holdings_log"]:
        print(f"{entry['date'].date()}  ({entry['n_scored']} tickers passed the coverage threshold)")
        print(f"  -> {', '.join(entry['holdings']) if entry['holdings'] else '(none - insufficient data)'}")

    print()
    print("=" * 72)
    print("PERFORMANCE  (Buffett Score top-10, quarterly rebalance, net of costs)")
    print("=" * 72)
    print(f"Quarters backtested:        {report['n_quarters']}")
    print(f"CAGR:                       {report['cagr']:.2%}")
    print(f"Benchmark CAGR (S&P 500 TR):{report['benchmark_cagr']:.2%}")
    print(f"Annualized volatility:      {report['annualized_vol']:.2%}")
    print(f"Sharpe ratio (rf=0):        {report['sharpe']:.2f}")
    print(f"Max drawdown:               {report['max_drawdown']:.2%}")
    print(f"Beta vs. S&P 500 TR:        {report['beta_vs_benchmark']:.2f}")
    print(f"Annualized alpha (CAPM, single-factor): {report['annualized_alpha']:.2%}")

    try:
        monthly_factors = fetch_monthly_factors()
        quarterly_factors = quarterly_factor_returns(monthly_factors, result["rebalance_dates"])
        mfa = multi_factor_alpha(
            result["quarterly_returns"].iloc[1:], quarterly_factors.iloc[1:], factor_cols=("Mkt-RF", "BAB", "QMJ")
        )
        print()
        print("=" * 72)
        print("MULTI-FACTOR ALPHA  (Mkt-RF + AQR's own BAB + QMJ series, OLS)")
        print("=" * 72)
        print(f"Annualized alpha (multi-factor):        {mfa['annualized_alpha']:.2%}")
        print(f"  vs. single-factor CAPM alpha above:   {report['annualized_alpha']:.2%}")
        print(f"Factor loadings: Mkt-RF={mfa['betas']['Mkt-RF']:.2f}  BAB={mfa['betas']['BAB']:.2f}  QMJ={mfa['betas']['QMJ']:.2f}")
        print(f"R-squared: {mfa['r_squared']:.2f}  ({mfa['n_obs']} quarterly obs, {mfa['n_params']} params - "
              f"{mfa['n_obs'] - mfa['n_params']} residual degrees of freedom, treat as directional only)")
        print("This is the same comparison the Buffett's Alpha paper itself makes: once you")
        print("control for BAB and QMJ exposure, how much alpha is actually left? Compare the")
        print("two alpha numbers above - if multi-factor alpha is much smaller than the CAPM")
        print("figure, that's consistent with the paper's own finding (alpha -> ~0.3% once")
        print("BAB/QMJ are controlled for), not a contradiction of it.")
    except RuntimeError as exc:
        print()
        print(f"Could not compute multi-factor alpha (factor data fetch failed): {exc}")
        mfa = None

    out_csv = Path(__file__).resolve().parent / "backtest_results.csv"
    pd.DataFrame({
        "date": result["rebalance_dates"],
        "quarterly_return": result["quarterly_returns"].values,
        "benchmark_return": bench_returns.values,
        "turnover": result["turnover"].values,
        "nav": result["nav"].values,
    }).to_csv(out_csv, index=False)
    print(f"\nFull quarterly series written to {out_csv}")

    print()
    print("=" * 72)
    print("CAVEATS (read before drawing any conclusions)")
    print("=" * 72)
    print(f"""- Only ~{LOOKBACK_YEARS} years of history: free yfinance annual statements don't go
  back further. {report['n_quarters']} quarters is not enough data to distinguish skill
  from noise - treat every number above as illustrative, not proof.
- Survivorship bias: the universe is today's {len(tickers)} large-cap survivors,
  backtested against their own past. Companies that would have been
  screened out or delisted along the way aren't in this universe at all.
- Look-ahead / reporting-lag: a company's annual report is treated as known
  the instant yfinance reports its fiscal year end date, with no allowance
  for the real-world filing delay (typically 6-10 weeks).
- Fundamentals (quality/safety/payout) only actually change when each
  company's own ~annual report rolls in; only the value factor (which
  depends on live price) moves every quarter.
- Flat {ONE_WAY_COST_BPS * 2}bps round-trip cost assumption on turnover - not a real
  slippage model, no market-impact or liquidity effects.
- Minimum data coverage threshold ({MIN_FACTOR_COVERAGE:.0%} of a factor's metrics) - the
  live screener now enforces this too, so this is shared, not a divergence.
- Sector-neutral scoring uses each ticker's CURRENT sector applied
  retroactively across the whole window (no free source of historical
  point-in-time GICS sector) - a ticker that was reclassified or pivoted
  business lines during the window is scored against today's peer group
  for its earlier quarters too.
- Beta mismatch with the live screener: the dashboard shows Yahoo's own
  '.info' beta (~5 years of monthly returns). There's no free source of a
  *historical* point-in-time version of that, so this backtest estimates
  beta from a trailing ~1 year of daily returns instead - a noisier, higher
  frequency measure that can diverge meaningfully (even flip sign) from
  Yahoo's for low-beta defensive names. The "safety" factor here is not
  directly comparable to what the live screener would show for the same
  ticker today.
- Multi-factor alpha is a genuine improvement over single-factor CAPM
  alpha (real AQR BAB/QMJ series, not a proxy) but still only ~14
  quarterly observations against 4 fitted parameters - treat the factor
  loadings and alpha as directional, not precise, same as everything else
  here. It also doesn't change the backtest's other limitations (short
  window, non-independent validation, survivorship bias) - it only fixes
  the specific "CAPM alpha overstates the edge" problem.
This is a research/education tool. Not investment advice.""")


if __name__ == "__main__":
    main()
