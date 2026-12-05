import numpy as np
import pandas as pd
import pytest

from src.scoring import (
    MIN_FACTOR_COVERAGE,
    _payout_sweet_spot_score,
    _zscore,
    _zscore_within_groups,
    build_scores,
)


def test_zscore_basic():
    s = pd.Series([1.0, 2.0, 3.0, 4.0, 5.0])
    z = _zscore(s)
    assert z.mean() == pytest.approx(0.0, abs=1e-9)
    assert z.std() == pytest.approx(1.0, abs=1e-9)
    assert z.iloc[2] == pytest.approx(0.0, abs=1e-9)  # the mean value z-scores to 0


def test_zscore_zero_std_returns_zeros_not_nan():
    s = pd.Series([5.0, 5.0, 5.0])
    z = _zscore(s)
    assert (z == 0.0).all()


def test_zscore_within_groups_large_group_uses_group_zscore():
    values = pd.Series([1, 2, 3, 4, 5, 6, 10, 20, 30], index=["x1", "x2", "x3", "x4", "x5", "x6", "y1", "y2", "y3"])
    groups = pd.Series(["X"] * 6 + ["Y"] * 3, index=values.index)
    result = _zscore_within_groups(values, groups, min_group_size=5)
    expected_x = _zscore(values[groups == "X"])
    pd.testing.assert_series_equal(result[groups == "X"], expected_x, check_names=False)


def test_zscore_within_groups_small_group_falls_back_to_global():
    values = pd.Series([1, 2, 3, 4, 5, 6, 10, 20, 30], index=["x1", "x2", "x3", "x4", "x5", "x6", "y1", "y2", "y3"])
    groups = pd.Series(["X"] * 6 + ["Y"] * 3, index=values.index)
    result = _zscore_within_groups(values, groups, min_group_size=5)
    expected_global = _zscore(values)
    # Y only has 3 members (< min_group_size=5), so it must match the GLOBAL
    # z-score, not a z-score computed from just its own 3 members.
    pd.testing.assert_series_equal(result[groups == "Y"], expected_global[groups == "Y"], check_names=False)


@pytest.mark.parametrize(
    "payout_ratio,expected",
    [
        (0.0, -1.0),    # pays nothing - penalized
        (-0.1, -1.0),   # negative (losses funding dividends) - penalized same as zero
        (2.0, -1.0),    # paying out way more than earned - penalized
        (0.4, 1.0),     # sweet spot (0.2-0.6)
        (0.2, 1.0),     # sweet spot lower boundary, inclusive
        (0.6, 1.0),     # sweet spot upper boundary, inclusive
        (0.1, 0.0),     # below sweet spot but positive - neutral
        (1.0, 0.0),     # above sweet spot but not extreme - neutral
    ],
)
def test_payout_sweet_spot_score(payout_ratio, expected):
    result = _payout_sweet_spot_score(pd.Series([payout_ratio]))
    assert result.iloc[0] == expected


def test_payout_sweet_spot_score_nan_passthrough():
    result = _payout_sweet_spot_score(pd.Series([np.nan]))
    assert result.iloc[0] is None


def _fundamentals(**overrides):
    """A fully-populated, reasonable fundamentals row - start from this and
    override just what a test cares about."""
    base = {
        "shortName": "Test Co", "sector": "Technology",
        "returnOnEquity": 0.20, "returnOnAssets": 0.10, "grossMargins": 0.5,
        "operatingMargins": 0.2, "grossProfitability": 0.3,
        "earningsGrowth": 0.1, "revenueGrowth": 0.05,
        "debtToEquity": 0.5, "currentRatio": 1.5, "beta": 0.8,
        "trailingPE": 15.0, "forwardPE": 14.0, "priceToBook": 2.0,
        "enterpriseToEbitda": 10.0, "fcfYield": 0.05,
        "dividendYield": 0.02, "payoutRatio": 0.3,
    }
    base.update(overrides)
    return base


def test_build_scores_fully_populated_tickers_get_real_scores():
    fundamentals = {
        "AAA": _fundamentals(sector="Technology"),
        "BBB": _fundamentals(sector="Technology", returnOnEquity=0.05),
        "CCC": _fundamentals(sector="Healthcare", returnOnEquity=0.30),
    }
    df = build_scores(fundamentals, sector_neutral=False)
    assert df["BuffettScore"].notna().all()


def test_build_scores_min_coverage_floor_nans_a_thin_factor():
    """A ticker missing most of a factor's metrics should get a NaN factor
    score (and therefore NaN BuffettScore) rather than a confident-looking
    number computed from 1-2 data points - this is the fix for the bug an
    adversarial code review flagged (a ticker with real data on only one
    quality metric used to still get a full quality score)."""
    thin = _fundamentals(sector="Technology")
    # Quality has 7 metrics; blank out all but one (returnOnEquity) -> 1/7 = 14% coverage, below the 50% floor.
    for metric in ["returnOnAssets", "grossMargins", "operatingMargins", "grossProfitability", "earningsGrowth", "revenueGrowth"]:
        thin[metric] = None

    fundamentals = {
        "THIN": thin,
        "NORMAL1": _fundamentals(sector="Technology", returnOnEquity=0.05),
        "NORMAL2": _fundamentals(sector="Technology", returnOnEquity=0.30),
        "NORMAL3": _fundamentals(sector="Technology", returnOnEquity=0.15),
        "NORMAL4": _fundamentals(sector="Technology", returnOnEquity=0.10),
        "NORMAL5": _fundamentals(sector="Technology", returnOnEquity=0.25),
    }
    df = build_scores(fundamentals, sector_neutral=False, min_coverage=MIN_FACTOR_COVERAGE)
    assert pd.isna(df.loc["THIN", "quality_score"])
    # Unlike backtest.py's score_one_quarter (deliberately stricter,
    # skipna=False), the live screener's BuffettScore is a mean over
    # whichever factors ARE present (skipna=True) - a thin quality factor
    # voids just that factor, not the whole composite. This is an
    # intentional, different design choice from the backtest, not a bug.
    assert pd.notna(df.loc["THIN", "BuffettScore"])
    # the fully-populated tickers should NOT be collateral damage
    assert df.loc["NORMAL1", "BuffettScore"] is not None
    assert pd.notna(df.loc["NORMAL1", "BuffettScore"])


def test_build_scores_coverage_floor_disabled_with_min_coverage_zero():
    thin = _fundamentals(sector="Technology")
    for metric in ["returnOnAssets", "grossMargins", "operatingMargins", "grossProfitability", "earningsGrowth", "revenueGrowth"]:
        thin[metric] = None
    fundamentals = {"THIN": thin, "OTHER": _fundamentals(sector="Technology", returnOnEquity=0.05)}
    df = build_scores(fundamentals, sector_neutral=False, min_coverage=0.0)
    assert pd.notna(df.loc["THIN", "quality_score"])


def test_build_scores_sector_neutral_changes_ranking_vs_universe_wide():
    """A stock that looks bad against the whole universe can look fine
    against its own (different) sector peers - sector_neutral should be
    able to flip relative ranking vs sector_neutral=False for exactly this
    reason; this is the behavior the live screener relies on."""
    fundamentals = {
        # five highly-levered "safe for a utility" names
        **{f"UTIL{i}": _fundamentals(sector="Utilities", debtToEquity=3.0) for i in range(5)},
        # one conservatively-levered tech name
        "TECH1": _fundamentals(sector="Technology", debtToEquity=0.1),
    }
    universe_wide = build_scores(fundamentals, sector_neutral=False)
    sector_neutral = build_scores(fundamentals, sector_neutral=True)
    # Under sector-neutral scoring the utilities are compared only to each
    # other (identical debtToEquity -> safety z-score of 0, i.e. "average
    # for a utility"), not penalized against TECH1's much lower leverage.
    assert sector_neutral.loc["UTIL0", "safety_score"] == pytest.approx(0.0, abs=1e-9)
    assert universe_wide.loc["UTIL0", "safety_score"] < sector_neutral.loc["UTIL0", "safety_score"]
