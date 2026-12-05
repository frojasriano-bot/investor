# Backtest findings (v3, full S&P 500, run 2026-12-05)

Supersedes v1 (cross-sectional) and v2 (sector-neutral, single-factor alpha
only). What changed since v2: two new safety metrics (interest coverage,
earnings volatility) and a new payout metric (buyback yield) are now part
of the Buffett Score on both the live screener and this backtest, and the
backtest now reports a genuine **multi-factor alpha** using AQR's own
published BAB and QMJ factor series (not a proxy) alongside Fama-French's
market factor and risk-free rate — see `src/factors.py`. Read
`research/buffetts_alpha_research.md` first; this document interprets the
numbers below through that research and doesn't repeat its caveats in full.

**Data-quality note on this run:** 434 of 503 tickers returned usable
price history (down from 494/503 on a calmer day) — this session hit
Yahoo Finance rate-limiting more than once while developing this feature.
Same "free, unaudited data" caveat as before, just a second live
demonstration of it.

**Headline numbers, strategy vs. benchmark, 15 quarters (2022-12 → 2026-09):**

| | Buffett Score top-10 (sector-neutral) | S&P 500 total return |
|---|---|---|
| CAGR | 35.92% | 21.85% |
| Annualized volatility | 12.62% | 12.03% |
| Sharpe ratio (rf=0) | 2.58 | 1.74 |
| Max drawdown | **-1.07%** | -4.33% |
| Beta vs. benchmark | **0.34** | 1.00 |
| Annualized alpha (CAPM, single-factor) | 25.46% | — |
| **Annualized alpha (multi-factor: Mkt-RF + BAB + QMJ)** | **23.51%** | — |

Factor loadings from the multi-factor regression: Mkt-RF = 0.10, BAB =
0.55, QMJ = **-0.56**. R² = 0.30 (15 quarterly observations, 4 fitted
parameters, 11 residual degrees of freedom).

## The honest reading of the multi-factor result — and it's a real finding, not a clean confirmation

Before this change, the hope (stated in v1/v2 of this document) was that
multi-factor alpha would shrink toward the actual paper's near-zero figure
once BAB/QMJ exposure was accounted for — the same pattern the real
*Buffett's Alpha* paper finds for Berkshire. **That's not what happened
here.** Alpha barely moved (25.46% → 23.51%), and the QMJ loading came
back **negative** — the opposite sign of what a "quality tilt" should
produce if this basket's returns actually ran through the quality
channel the paper describes.

Three honest explanations, not mutually exclusive:

1. **Low R² (0.30) mechanically produces a large residual alpha.** These
   three factors only explain 30% of this basket's quarterly return
   variance. Whatever's driving the other 70% isn't BAB, QMJ, or the
   market — the "factor zoo" caution in the research doc's section 9.2
   applies directly: a large alpha against an incomplete factor set isn't
   evidence of skill, it's evidence the regression is missing whatever
   actually explains the returns.
2. **The holdings don't look like a clean quality tilt.** This quarter's
   top-10 — EIX, CF, EOG, MU, APA, AOS, CMCSA, MO, PGR, EXE — and the
   pattern across the full window skew toward energy/materials cyclicals
   (EOG, CF, APA, STLD) and semiconductor cyclicals (KLAC, LRCX, AVGO,
   NVDA, MU) more than textbook "safe, boring, high-quality" names. A
   commodity-cyclical tilt isn't what BAB/QMJ are built to explain, so of
   course they don't explain it well.
3. **11 residual degrees of freedom is not enough to trust the sign of a
   coefficient**, let alone two (BAB=+0.55, QMJ=-0.56) that may simply be
   fighting each other over shared variance in a small, collinear sample,
   rather than reflecting real, opposite-signed exposures.

**This is a more honest result than a clean "alpha shrinks toward zero"
would have been.** It shows the multi-factor decomposition doesn't
automatically validate the methodology just because you ran it — sometimes
it tells you the strategy isn't actually running through the channel you
hoped it was.

## Still true from v2: the rest of the risk profile is a clean BAB-style result

Beta of 0.34 and a max drawdown of -1.07% (vs. the benchmark's -4.33%) for
a CAGR that *beat* the benchmark (35.92% vs 21.85%) is still a textbook
low-beta, high-risk-adjusted-return shape — consistent with section 2 of
the research doc regardless of what the alpha decomposition says about
*why*. Turnover stayed low in the back half of the window (0.2-0.4 most
quarters), echoing the low-turnover pattern noted in earlier versions of
this document.

## Everything else from v2 still applies unchanged

Backtest independence (this replays the same scoring code the live
screener uses, not a held-out test — see src/scoring.py's shared imports),
survivorship bias, the retroactive-sector approximation, the beta
reconstruction mismatch with the live screener, and the short ~4-year
window are all unchanged from v2 and not repeated in full here.

## Bottom line

The risk profile (low beta, small drawdown, decent Sharpe) still looks
like a BAB-style result. The alpha decomposition — the specific thing
this version was built to test — came back inconclusive at best: a large
alpha that didn't shrink, a wrong-signed QMJ loading, and only 11 residual
degrees of freedom to trust any of it. Section 9.6 of
`buffetts_alpha_research.md` ("the honest bottom line") still applies:
treat this as a disciplined starting shortlist worth continuing to track
(see `src/journal.py` and `src/paper_investor.py`'s simulated portfolio),
not as proof — and treat this specific quarter's multi-factor result as a
reason for *more* skepticism about the alpha figure, not less.
