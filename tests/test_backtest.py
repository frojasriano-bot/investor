import pandas as pd
import pytest

from src.backtest import (
    compute_point_in_time_metrics,
    performance_report,
    score_one_quarter,
)


def _metrics_row(ticker, sector, **overrides):
    base = {
        "ticker": ticker, "date": pd.Timestamp("2024-01-01"), "sector": sector,
        "returnOnEquity": 0.20, "returnOnAssets": 0.10, "grossMargins": 0.5,
        "operatingMargins": 0.2, "grossProfitability": 0.3,
        "earningsGrowth": 0.1, "revenueGrowth": 0.05,
        "debtToEquity": 0.5, "currentRatio": 1.5, "beta": 0.8,
        "trailingPE": 15.0, "priceToBook": 2.0,
        "enterpriseToEbitda": 10.0, "fcfYield": 0.05,
        "dividendYield": 0.02, "payoutRatio": 0.3,
    }
    base.update(overrides)
    return base


def test_score_one_quarter_coverage_floor_nans_thin_factor():
    thin = _metrics_row("THIN", "Technology")
    for metric in ["returnOnAssets", "grossMargins", "operatingMargins", "grossProfitability", "earningsGrowth", "revenueGrowth"]:
        thin[metric] = None
    metrics = pd.DataFrame([
        thin,
        _metrics_row("N1", "Technology", returnOnEquity=0.05),
        _metrics_row("N2", "Technology", returnOnEquity=0.30),
        _metrics_row("N3", "Technology", returnOnEquity=0.15),
        _metrics_row("N4", "Technology", returnOnEquity=0.10),
        _metrics_row("N5", "Technology", returnOnEquity=0.25),
    ])
    scores = score_one_quarter(metrics, min_coverage=0.5, sector_neutral=False)
    assert pd.isna(scores.loc["THIN", "quality_score"])
    assert pd.isna(scores.loc["THIN", "BuffettScore"])
    assert pd.notna(scores.loc["N1", "BuffettScore"])


def test_score_one_quarter_sector_neutral_matches_live_screener_semantics():
    metrics = pd.DataFrame([
        *[_metrics_row(f"UTIL{i}", "Utilities", debtToEquity=3.0) for i in range(5)],
        _metrics_row("TECH1", "Technology", debtToEquity=0.1),
    ])
    universe_wide = score_one_quarter(metrics, sector_neutral=False)
    sector_neutral = score_one_quarter(metrics, sector_neutral=True)
    assert sector_neutral.loc["UTIL0", "safety_score"] == pytest.approx(0.0, abs=1e-9)
    assert universe_wide.loc["UTIL0", "safety_score"] < sector_neutral.loc["UTIL0", "safety_score"]


def test_score_one_quarter_buffett_score_requires_all_four_factors():
    """backtest.py is intentionally stricter than the live screener here:
    BuffettScore uses skipna=False, so even one missing factor voids the
    composite rather than averaging whatever's left."""
    row = _metrics_row("ONEFACTOR", "Technology")
    for metric in ["debtToEquity", "currentRatio", "beta"]:
        row[metric] = None
    metrics = pd.DataFrame([row, _metrics_row("NORMAL", "Technology")])
    scores = score_one_quarter(metrics, min_coverage=0.5)
    assert pd.isna(scores.loc["ONEFACTOR", "safety_score"])  # 0/3 safety metrics present
    assert pd.isna(scores.loc["ONEFACTOR", "BuffettScore"])  # void the whole composite
    assert pd.notna(scores.loc["NORMAL", "BuffettScore"])


def test_negative_equity_does_not_flip_roe_or_debt_to_equity_sign():
    """Regression test for the bug an adversarial code review found: a
    company with negative book equity AND negative net income used to
    compute ni/equity = a POSITIVE number, reading as "profitable" when
    it's actually lossmaking with negative equity. Must be None, not a
    sign-flipped number."""
    fundamentals = pd.DataFrame(
        {
            "Net Income": [-100.0],
            "Total Revenue": [1000.0],
            "Gross Profit": [500.0],
            "Operating Income": [200.0],
            "EBITDA": [250.0],
            "Total Assets": [2000.0],
            "Stockholders Equity": [-50.0],  # negative equity
            "Current Assets": [300.0],
            "Current Liabilities": [200.0],
            "Total Debt": [800.0],
            "Cash And Cash Equivalents": [100.0],
            "Free Cash Flow": [50.0],
            "Cash Dividends Paid": [-10.0],
        },
        index=[pd.Timestamp("2023-01-01")],
    )
    price = pd.DataFrame({"Close": [20.0], "Adj Close": [20.0]}, index=[pd.Timestamp("2023-06-01")])
    shares = pd.Series([100.0], index=[pd.Timestamp("2023-06-01")])
    history = {"NEGEQ": {"fundamentals": fundamentals, "price": price, "shares": shares, "sector": "Technology"}}

    metrics = compute_point_in_time_metrics(history, [pd.Timestamp("2023-09-30")])
    row = metrics.iloc[0]

    assert row["returnOnEquity"] is None, "negative equity must not silently produce a positive ROE"
    assert row["debtToEquity"] is None, "negative equity must not silently produce a nonsensical D/E"
    assert row["priceToBook"] is None, "negative book value per share must not produce a P/B"
    # sanity check the guard isn't overzealous: ROA (divides by assets, always
    # positive here) should still compute normally, correctly negative.
    assert row["returnOnAssets"] == pytest.approx(-100.0 / 2000.0)


def test_positive_equity_computes_normally():
    fundamentals = pd.DataFrame(
        {
            "Net Income": [100.0], "Total Revenue": [1000.0], "Gross Profit": [500.0],
            "Operating Income": [200.0], "EBITDA": [250.0], "Total Assets": [2000.0],
            "Stockholders Equity": [500.0], "Current Assets": [300.0], "Current Liabilities": [200.0],
            "Total Debt": [300.0], "Cash And Cash Equivalents": [100.0],
            "Free Cash Flow": [50.0], "Cash Dividends Paid": [-10.0],
        },
        index=[pd.Timestamp("2023-01-01")],
    )
    price = pd.DataFrame({"Close": [20.0], "Adj Close": [20.0]}, index=[pd.Timestamp("2023-06-01")])
    shares = pd.Series([100.0], index=[pd.Timestamp("2023-06-01")])
    history = {"OK": {"fundamentals": fundamentals, "price": price, "shares": shares, "sector": "Technology"}}

    metrics = compute_point_in_time_metrics(history, [pd.Timestamp("2023-09-30")])
    row = metrics.iloc[0]
    assert row["returnOnEquity"] == pytest.approx(100.0 / 500.0)
    assert row["debtToEquity"] == pytest.approx(300.0 / 500.0)


def test_performance_report_matches_hand_calculation():
    """Values hand-derived independently (not just re-deriving the code's
    own formula) - see the session notes. Index 0 is the placeholder
    "no prior position" quarter that performance_report drops."""
    dates = pd.date_range("2026-01-01", periods=5, freq="QE")
    quarterly_returns = pd.Series([0.0, 0.10, -0.05, 0.08, 0.02], index=dates)
    benchmark_returns = pd.Series([0.0, 0.08, 0.03, 0.05, 0.01], index=dates)

    report = performance_report(quarterly_returns, benchmark_returns)

    assert report["n_quarters"] == 4
    assert report["cagr"] == pytest.approx(0.151172, abs=1e-5)
    assert report["annualized_vol"] == pytest.approx(0.1350309, abs=1e-5)
    assert report["sharpe"] == pytest.approx(1.110857, abs=1e-4)
    assert report["max_drawdown"] == pytest.approx(-0.05, abs=1e-6)
    assert report["beta_vs_benchmark"] == pytest.approx(1.6168224, abs=1e-4)
    assert report["annualized_alpha"] == pytest.approx(-0.1248598, abs=1e-4)
    assert report["benchmark_cagr"] == pytest.approx(0.1797002, abs=1e-5)


def test_nan_statement_value_does_not_leak_through_as_a_computed_ratio():
    """Regression test for a real bug found while adding interestCoverage:
    row.get(...) on a financial-statement Series returns NaN (truthy in
    Python) for a genuinely-missing value, not None - a plain
    `x is not None` check silently lets it through, producing e.g.
    ebit / nan = nan instead of correctly treating it as missing."""
    fundamentals = pd.DataFrame(
        {
            "Net Income": [100.0], "Total Revenue": [1000.0], "Gross Profit": [500.0],
            "Operating Income": [200.0], "EBITDA": [250.0], "EBIT": [220.0],
            "Interest Expense": [float("nan")],  # genuinely missing, NaN not None
            "Total Assets": [2000.0], "Stockholders Equity": [500.0],
            "Current Assets": [300.0], "Current Liabilities": [200.0],
            "Total Debt": [300.0], "Cash And Cash Equivalents": [100.0],
            "Free Cash Flow": [50.0], "Cash Dividends Paid": [-10.0],
            "Repurchase Of Capital Stock": [float("nan")],
        },
        index=[pd.Timestamp("2023-01-01")],
    )
    price = pd.DataFrame({"Close": [20.0], "Adj Close": [20.0]}, index=[pd.Timestamp("2023-06-01")])
    shares = pd.Series([100.0], index=[pd.Timestamp("2023-06-01")])
    history = {"NANROW": {"fundamentals": fundamentals, "price": price, "shares": shares, "sector": "Technology"}}

    metrics = compute_point_in_time_metrics(history, [pd.Timestamp("2023-09-30")])
    row = metrics.iloc[0]

    assert row["interestCoverage"] is None, "NaN interest expense must not silently compute a ratio"
    assert row["buybackYield"] is None, "NaN buyback amount must not silently compute a ratio"
    # sanity check the fix isn't overzealous: a real (non-NaN) EBIT should
    # still participate normally elsewhere
    assert row["returnOnEquity"] == pytest.approx(100.0 / 500.0)
