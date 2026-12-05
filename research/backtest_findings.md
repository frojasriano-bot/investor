# Backtest findings (v1, full S&P 500, run 2026-12-05)

This is the first real run of `notebooks/backtest_buffett_score.py` against
the full S&P 500 (503 tickers, `--sp500`) instead of the small default
universe — i.e. pulling as much free history as Yahoo Finance will give us
(~4 years of annual fundamentals, full daily price history) and applying
the methodology agreed in `src/backtest.py`. Read
`research/buffetts_alpha_research.md` first — this document interprets the
numbers below *through* that research, and repeats none of its caveats in
full.

**Headline numbers, strategy vs. benchmark, 15 quarters (2022-12 → 2026-09):**

| | Buffett Score top-10 | S&P 500 total return |
|---|---|---|
| CAGR | 21.74% | 21.85% |
| Annualized volatility | 9.19% | 12.03% |
| Sharpe ratio (rf=0) | 2.23 | 1.74 |
| Max drawdown | **-1.19%** | -4.33% |
| Beta vs. benchmark | **0.44** | 1.00 |
| Annualized alpha (CAPM, 1-factor) | 11.26% | — |

## What this actually shows

**The honest headline is not "beats the market" — it's "matched the
market's return while taking less than half the market's systematic
risk."** CAGR is statistically indistinguishable from the benchmark
(21.74% vs 21.85%, and this is 15 data points — see below). What's
different is *how* that return was earned: beta of 0.44, roughly a third
of the volatility-adjusted drawdown, max drawdown of -1.19% vs the
benchmark's -4.33%.

That is almost a textbook illustration of section 2 of the research doc
(**Betting Against Beta**): a portfolio tilted toward safe, low-beta,
quality, reasonably-priced stocks earns *market-like returns for
much-less-than-market risk*, rather than necessarily beating the market
outright on raw return. That is also specifically what Frazzini-Kabiller-
Pedersen say Berkshire itself does (section 1) — low beta, high risk-
adjusted return, not high raw return every year.

## Why the alpha and Sharpe numbers should NOT be taken at face value

Two numbers above look spectacular in isolation, and both need to be
immediately discounted for reasons the research doc itself anticipates:

1. **Sharpe 2.23** is *higher than Berkshire's actual 1976-2017 Sharpe of
   0.76* (section 1) — on 15 quarterly data points, covering one specific,
   fairly calm bull-market stretch. This is exactly the small-sample
   problem already flagged in the backtest's own caveat list ("15 quarters
   is not enough data to distinguish skill from noise"). A Sharpe ratio
   estimated on <4 years of quarterly data has enormous standard error;
   treat this number as "did fine in this one recent window," not "better
   than Buffett."

2. **Alpha 11.26%** is a *single-factor (market-only, CAPM) alpha* — the
   intercept of regressing quarterly returns on the benchmark alone. The
   actual *Buffett's Alpha* paper's famous ~0.3%-and-statistically-
   insignificant alpha figure (section 1) is what's left **after
   controlling for BAB and QMJ exposure**, not a single-factor alpha. Our
   11.26% almost certainly isn't nine points of real skill — it's mostly
   *unmeasured quality/value/safety factor exposure* that a proper
   multi-factor regression would reclassify as "beta to BAB/QMJ," not
   alpha. In other words: this number is *consistent with*, not a
   contradiction of, the paper's core claim that Buffett-style outperformance
   is mostly replicable factor tilt, not magic. Section 9.2's "factor zoo"
   caution (Harvey-Liu-Zhu) applies directly here — don't trust a single
   headline number computed on this little data without the multi-factor
   decomposition the original researchers actually did.

## A data artifact worth knowing about: the first quarter is thin

Only 15/503 tickers passed the 50% coverage threshold in the very first
rebalance (2022-12-30), vs. 319-391 in every subsequent quarter. This isn't
a bug: `earningsGrowth`/`revenueGrowth` need a *prior* annual report to
compute a year-over-year change, and the earliest quarter in a ~4-year
lookback sits right at the edge of the fetched annual-statement window —
most companies simply don't have an earlier statement in-sample to diff
against yet. The quality factor (and therefore the coverage threshold) is
thin for that one quarter by construction. Fetching one extra year back
(for the growth calc only, not the backtest window itself) would fix this
cleanly if it's worth doing later.

## A secondary, unplanned observation: turnover fell over time

Turnover in the CSV output drops from 1.0-1.6 in the first few quarters to
0.0-0.6 in the back half of the window — the portfolio got "stickier,"
repeatedly holding names like VICI, TPL, BNY, BLK, KLAC, MO, TROW, DHI
across many consecutive quarters rather than fully rotating each time.
That's a nice incidental echo of section 6/8.6's point about Buffett's own
low-turnover philosophy, though it fell out of the methodology rather than
being engineered — worth noting, not worth over-reading.

## Known mismatch with the live screener (already true, now more visible at scale)

`src/backtest.py` still scores cross-sectionally (universe-wide), not
sector-neutrally — the live dashboard's sector-neutral toggle
(`src/scoring.py`) was never applied to the backtester (a deliberate scope
decision when the backtester was built, see its own commit history). Across
the full S&P 500 this matters more than it did on the small 54-stock
default universe: the holdings lists above lean toward sectors like
financials/real estate (BNY, BLK, VICI, ARE, TROW) and may be under-
representing sectors that sector-neutral scoring would surface (utilities,
industrials) per the dashboard's own validated finding when sector-neutral
scoring was added. If you want the backtest to match what the dashboard
would suggest today, this divergence would need to be closed — it hasn't
been, and section 9.5 of the research doc flags exactly this
(cross-sectional, not sector-neutral) as a known weakness of the broader
implementation.

## Bottom line

Directionally consistent with the research (low beta, market-like return,
far smaller drawdown — the BAB/QMJ story), but the sample is far too short
to call this evidence the strategy works, and the standout alpha/Sharpe
numbers are artifacts of a single-factor, small-sample calculation rather
than a rigorous multi-factor result like the original papers'. Section 9.6
of `buffetts_alpha_research.md` ("the honest bottom line") applies to this
run without modification: treat it as a disciplined starting shortlist
worth continuing to track (see the new suggestion journal,
`src/journal.py`), not as proof.
