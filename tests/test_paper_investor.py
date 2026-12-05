import pandas as pd
import pytest

from src.paper_investor import simulate_paper_investor


class _FakePriceSeries:
    """A minimal stand-in for `yf.Ticker(t).history(...)["Adj Close"]` with
    a hand-picked price at each date this test cares about."""

    def __init__(self, prices: dict[str, float]):
        self._series = pd.Series(
            list(prices.values()), index=pd.to_datetime(list(prices.keys()))
        ).sort_index()

    def history(self, start=None, auto_adjust=False):
        s = self._series[self._series.index >= pd.Timestamp(start)]
        return pd.DataFrame({"Adj Close": s})


class _FakeTicker:
    def __init__(self, series_by_symbol: dict[str, _FakePriceSeries]):
        self._series_by_symbol = series_by_symbol

    def __call__(self, symbol: str) -> _FakePriceSeries:
        return self._series_by_symbol[symbol]


def test_simulate_paper_investor_matches_hand_calculation():
    """Two rebalances, fully switching out of A into B, then marked to
    market at a fixed 'now' - every number here is hand-computed, not
    re-derived from the function under test."""
    day1 = pd.Timestamp("2026-01-01")
    day2 = pd.Timestamp("2026-04-01")
    now = pd.Timestamp("2026-07-01")

    journal = pd.DataFrame([
        {"date": day1, "ticker": "A"},
        {"date": day2, "ticker": "B"},
    ])

    prices = {
        "A": _FakePriceSeries({"2026-01-01": 100.0, "2026-04-01": 110.0, "2026-07-01": 999.0}),
        "B": _FakePriceSeries({"2026-01-01": 1.0, "2026-04-01": 50.0, "2026-07-01": 60.0}),
        "^SP500TR": _FakePriceSeries({"2026-01-01": 200.0, "2026-04-01": 210.0, "2026-07-01": 220.0}),
    }
    fetcher = _FakeTicker(prices)

    result = simulate_paper_investor(journal, initial_capital=10_000.0, price_fetcher=fetcher, now=now)

    # Day 1: $10,000 all into A at $100 -> 100 shares.
    # Day 2: A worth 100*110 = $11,000, fully rotated into B at $50 -> 220 shares.
    # Now: B worth 220*60 = $13,200.
    assert result["final_value"] == pytest.approx(13_200.0)
    assert result["total_return"] == pytest.approx(13_200.0 / 10_000.0 - 1)

    # Benchmark: $10,000 at 200 on day1 -> 50 units, worth 50*220 = $11,000 now.
    assert result["benchmark_final_value"] == pytest.approx(11_000.0)
    assert result["benchmark_total_return"] == pytest.approx(0.10)

    assert result["n_rebalances"] == 2
    history = result["history"]
    assert len(history) == 3  # day1, day2, now
    assert history.iloc[0]["portfolio_value"] == pytest.approx(10_000.0)
    assert history.iloc[1]["portfolio_value"] == pytest.approx(11_000.0)
    assert history.iloc[2]["portfolio_value"] == pytest.approx(13_200.0)


def test_simulate_paper_investor_equal_weights_multiple_tickers_on_same_day():
    day1 = pd.Timestamp("2026-01-01")
    now = pd.Timestamp("2026-02-01")
    journal = pd.DataFrame([
        {"date": day1, "ticker": "A"},
        {"date": day1, "ticker": "B"},
    ])
    prices = {
        "A": _FakePriceSeries({"2026-01-01": 100.0, "2026-02-01": 120.0}),  # +20%
        "B": _FakePriceSeries({"2026-01-01": 50.0, "2026-02-01": 40.0}),    # -20%
        "^SP500TR": _FakePriceSeries({"2026-01-01": 100.0, "2026-02-01": 100.0}),
    }
    result = simulate_paper_investor(journal, initial_capital=10_000.0, price_fetcher=_FakeTicker(prices), now=now)
    # $5,000 into A (+20% -> $6,000) and $5,000 into B (-20% -> $4,000) = $10,000 net (gains and losses offset).
    assert result["final_value"] == pytest.approx(10_000.0)
    assert result["total_return"] == pytest.approx(0.0, abs=1e-9)


def test_simulate_paper_investor_empty_journal_raises():
    with pytest.raises(ValueError):
        simulate_paper_investor(pd.DataFrame(columns=["date", "ticker"]))


def test_simulate_paper_investor_survives_a_failed_ticker_fetch():
    """Regression test for a real bug found while demoing this script:
    the except-branch fallback for a failed price fetch used
    pd.Series(dtype=float) with no index, defaulting to a RangeIndex -
    comparing that against a Timestamp later (`index <= date`) raises
    TypeError instead of being treated as 'no data for this ticker'."""
    day1 = pd.Timestamp("2026-01-01")
    now = pd.Timestamp("2026-02-01")
    journal = pd.DataFrame([
        {"date": day1, "ticker": "GOOD"},
        {"date": day1, "ticker": "BROKEN"},
    ])

    class _FailingSeries:
        def history(self, start=None, auto_adjust=False):
            raise RuntimeError("simulated network failure")

    prices = {
        "GOOD": _FakePriceSeries({"2026-01-01": 100.0, "2026-02-01": 110.0}),
        "BROKEN": _FailingSeries(),
        "^SP500TR": _FakePriceSeries({"2026-01-01": 100.0, "2026-02-01": 100.0}),
    }
    result = simulate_paper_investor(journal, initial_capital=10_000.0, price_fetcher=_FakeTicker(prices), now=now)
    # BROKEN never had usable data, so the full $10,000 should go into GOOD alone.
    assert result["final_value"] == pytest.approx(10_000.0 * 1.10)
