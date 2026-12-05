"""Demo: simulates a hypothetical $10,000 investor who actually followed a
rotating set of fake-but-plausible "suggestions" over the last ~2 years,
using REAL historical prices (not mocked) - a synthetic journal, a real
simulation. Useful for seeing src/paper_investor.py's output without
waiting for the real suggestion journal (data/suggestion_journal.csv) to
accumulate real history.

This does NOT read or write data/suggestion_journal.csv - the journal
constructed here is entirely synthetic and local to this script.

Run with:  python notebooks/demo_paper_investor.py
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.paper_investor import simulate_paper_investor

# A fake rotation through real, well-known large-caps at four past dates -
# NOT what the real screener actually suggested on these dates, just
# plausible stand-ins to exercise the simulation against real price history.
FAKE_JOURNAL = pd.DataFrame([
    {"date": pd.Timestamp("2024-06-03"), "ticker": "KO"},
    {"date": pd.Timestamp("2024-06-03"), "ticker": "JNJ"},
    {"date": pd.Timestamp("2024-12-02"), "ticker": "MCD"},
    {"date": pd.Timestamp("2024-12-02"), "ticker": "PG"},
    {"date": pd.Timestamp("2025-06-02"), "ticker": "AAPL"},
    {"date": pd.Timestamp("2025-06-02"), "ticker": "MSFT"},
    {"date": pd.Timestamp("2025-12-01"), "ticker": "XOM"},
    {"date": pd.Timestamp("2025-12-01"), "ticker": "JPM"},
])


def main() -> None:
    print("=" * 72)
    print("FAKE suggestion journal used for this demo (not the real one):")
    print("=" * 72)
    print(FAKE_JOURNAL.to_string(index=False))
    print()

    result = simulate_paper_investor(FAKE_JOURNAL, initial_capital=10_000.0)

    print("=" * 72)
    print("SIMULATED PAPER PORTFOLIO (illustration only - not a real portfolio)")
    print("=" * 72)
    print(result["history"].to_string(index=False))
    print()
    print(f"Initial capital:            ${result['initial_capital']:,.2f}")
    print(f"Final value:                ${result['final_value']:,.2f}")
    print(f"Total return:               {result['total_return']:+.2%}")
    print(f"S&P 500 (same period):      ${result['benchmark_final_value']:,.2f}  ({result['benchmark_total_return']:+.2%})")
    print(f"Rebalances simulated:       {result['n_rebalances']}")
    print()
    print("No transaction costs, slippage, tax, or partial-share rounding modeled.")
    print("This is a research/education tool. Not investment advice.")


if __name__ == "__main__":
    main()
