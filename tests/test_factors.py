import numpy as np
import pandas as pd
import pytest

from src.factors import multi_factor_alpha, quarterly_factor_returns


def test_multi_factor_alpha_recovers_known_coefficients_with_zero_noise():
    """Construct strategy returns as an EXACT linear combination of known
    factor loadings plus a known alpha, with zero noise - OLS must recover
    those exact coefficients. Not circular: the expected values come from
    how the data was built, not from the function under test."""
    dates = pd.date_range("2024-01-01", periods=6, freq="QE")
    mkt_rf = pd.Series([0.05, -0.02, 0.03, 0.01, -0.01, 0.04], index=dates)
    bab = pd.Series([0.01, 0.02, -0.01, 0.015, 0.0, -0.005], index=dates)
    qmj = pd.Series([0.02, -0.01, 0.015, -0.02, 0.01, 0.0], index=dates)
    rf = pd.Series([0.005] * 6, index=dates)

    true_alpha, b_mkt, b_bab, b_qmj = 0.01, 0.5, 0.3, -0.2
    excess = true_alpha + b_mkt * mkt_rf + b_bab * bab + b_qmj * qmj
    strategy = excess + rf  # strategy - RF == excess exactly, by construction

    factors = pd.DataFrame({"Mkt-RF": mkt_rf, "BAB": bab, "QMJ": qmj, "RF": rf})
    result = multi_factor_alpha(strategy, factors, factor_cols=("Mkt-RF", "BAB", "QMJ"))

    assert result["n_obs"] == 6
    assert result["n_params"] == 4
    assert result["annualized_alpha"] == pytest.approx(true_alpha * 4, abs=1e-9)
    assert result["betas"]["Mkt-RF"] == pytest.approx(b_mkt, abs=1e-9)
    assert result["betas"]["BAB"] == pytest.approx(b_bab, abs=1e-9)
    assert result["betas"]["QMJ"] == pytest.approx(b_qmj, abs=1e-9)
    assert result["r_squared"] == pytest.approx(1.0, abs=1e-9)  # zero noise -> perfect fit


def test_multi_factor_alpha_drops_rows_missing_any_required_column():
    dates = pd.date_range("2024-01-01", periods=4, freq="QE")
    factors = pd.DataFrame(
        {
            "Mkt-RF": [0.05, 0.02, np.nan, 0.01],
            "BAB": [0.01, 0.02, 0.01, 0.0],
            "QMJ": [0.02, -0.01, 0.01, 0.0],
            "RF": [0.005, 0.005, 0.005, 0.005],
        },
        index=dates,
    )
    strategy = pd.Series([0.1, 0.05, 0.05, 0.03], index=dates)
    result = multi_factor_alpha(strategy, factors)
    assert result["n_obs"] == 3  # the row with a NaN Mkt-RF must be dropped


def test_quarterly_factor_returns_buckets_by_calendar_quarter_not_exact_date():
    """Regression test for the bug this function was specifically written
    to avoid: rebalance_dates are snapped to the nearest trading day
    (e.g. 2023-03-30), which is BEFORE the calendar quarter-end
    (2023-03-31) that the monthly factor data is dated on. A naive
    `index <= date` comparison would drop March's factor return from Q1
    entirely; bucketing by calendar quarter period must not."""
    monthly = pd.DataFrame(
        {"Mkt-RF": [0.01, 0.02, 0.03, 0.01, -0.01, 0.02]},
        index=pd.to_datetime(["2023-01-31", "2023-02-28", "2023-03-31", "2023-04-30", "2023-05-31", "2023-06-30"]),
    )
    rebalance_dates = [pd.Timestamp("2022-12-30"), pd.Timestamp("2023-03-30"), pd.Timestamp("2023-06-29")]
    result = quarterly_factor_returns(monthly, rebalance_dates)

    expected_q1 = (1.01 * 1.02 * 1.03) - 1  # Jan + Feb + Mar, including Mar 31's data point
    assert result.loc[pd.Timestamp("2023-03-30"), "Mkt-RF"] == pytest.approx(expected_q1)

    expected_q2 = (1.01 * 0.99 * 1.02) - 1  # Apr + May + Jun
    assert result.loc[pd.Timestamp("2023-06-29"), "Mkt-RF"] == pytest.approx(expected_q2)

    # placeholder first quarter is always zero, matching the backtest's
    # own "no prior position" convention
    assert result.loc[pd.Timestamp("2022-12-30"), "Mkt-RF"] == 0.0
