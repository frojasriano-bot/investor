# Backtest findings (v2, sector-neutral, full S&P 500, run 2026-12-05)

Supersedes the original v1 run. Two methodology changes since v1: (1) the
live screener's minimum-data-coverage floor is now shared by both, instead
of being backtest-only; (2) **the backtest is now sector-neutral by
default**, matching the live dashboard's default (previously the backtest
scored cross-sectionally while the dashboard didn't — a real divergence,
now closed; see `src/backtest.py`'s module docstring for the retroactive-
sector caveat this introduces instead). Read
`research/buffetts_alpha_research.md` first — this document interprets the
numbers below *through* that research and repeats none of its caveats in
full.

**Data-quality note on this specific run:** partway through, Yahoo Finance
began rate-limiting this session (`YFRateLimitError`, HTTP 429/401 "Invalid
Crumb") after a day of heavy repeated testing. Price history was only
obtained for 322 of 503 tickers (vs. 494/503 on the v1 run, same free
endpoint, a calmer day). This isn't a methodology problem — it's the
project's own disclosed "free, unaudited data" caveat happening live, in
real time, while writing this. Treat the exact figures below as somewhat
noisier than the v1 run for that reason; a re-run on a day Yahoo isn't
rate-limiting this IP would likely differ.

**Headline numbers, strategy vs. benchmark, 15 quarters (2022-12 → 2026-09):**

| | Buffett Score top-10 (sector-neutral) | S&P 500 total return |
|---|---|---|
| CAGR | 27.13% | 21.85% |
| Annualized volatility | 10.89% | 12.03% |
| Sharpe ratio (rf=0) | 2.32 | 1.74 |
| Max drawdown | **-1.36%** | -4.33% |
| Beta vs. benchmark | **0.25** | 1.00 |
| Annualized alpha (CAPM, 1-factor) | 20.05% | — |

## What changed vs. the v1 (non-sector-neutral) run

Sector-neutral scoring surfaced a different, more sector-diverse set of
holdings — utilities (EIX), basic materials (CF), consumer discretionary
(DPZ, BF-B), alongside the financials/real-estate-heavy tilt the v1 run
showed. This *also* outright beat the benchmark on raw CAGR this time
(27.13% vs 21.85%), not just matched it — but with beta even lower (0.25
vs 0.44) and drawdown similarly shallow. Directionally the same BAB/QMJ
story as before, just a stronger version of it in this particular 15-point
sample. That "stronger" result should make you *more* suspicious of
small-sample noise, not more confident — see below.

## Why the alpha and Sharpe numbers should NOT be taken at face value

1. **Sharpe 2.32** (up from 2.23 in v1) is further still above Berkshire's
   actual 1976-2017 Sharpe of 0.76 (research doc section 1), on the same 15
   quarterly points as before. A number moving further into "implausibly
   good" territory between two methodology tweaks is a sign of small-sample
   sensitivity to specification choices, not improving evidence.
2. **Alpha 20.05%** is, as before, a single-factor (market-only, CAPM)
   alpha — not the multi-factor, BAB/QMJ-controlled alpha the actual paper
   computes (which lands near zero). This number is *consistent with*,
   not evidence against, the paper's core claim that the apparent edge is
   mostly unmeasured factor exposure. See section 9.2's "factor zoo"
   caution (Harvey-Liu-Zhu) — don't trust a single headline number computed
   on this little data without the decomposition the original researchers did.
3. **An independent adversarial review of this project's methodology** (run
   separately from this document) flagged something worth repeating here
   plainly: this backtest is not an *independent* validation of the live
   scoring methodology. `src/backtest.py` imports `FACTORS`, `METRIC_MAP`,
   and the z-scoring functions directly from `src/scoring.py` — it replays
   the already-finalized methodology against the one historical window
   available, rather than testing the idea against held-out data. Read this
   backtest as "a replay of today's methodology over the recent past," not
   as independent proof the methodology is right.

## The first-quarter coverage figure moved, and the reason is now partly data-quality noise, not just methodology

Under sector-neutral scoring, far more tickers now clear the coverage
threshold in the first quarter than in the original v1 run — but this run
also had Yahoo rate-limiting degrading price-history availability
mid-fetch (see the data-quality note above). The two effects are tangled
together in this particular run's numbers; the original explanation still
holds structurally (`earningsGrowth`/`revenueGrowth` need a prior annual
report, thinnest at the window's edge), but don't read the exact
per-quarter counts in a fresh run of this script as directly comparable to
either v1 or this run without checking the "got price history for N/503"
line first.

## Turnover still fell over time

Holdings got "stickier" in the back half of the window (BKNG, BNY, KLAC,
CF, EOG, CMCSA, FAST recur across many consecutive quarters) — the same
incidental echo of low-turnover investing noted in v1, not materially
changed by sector-neutral scoring.

## Methodology mismatch with the live screener: now closed, with a new caveat in its place

v1's biggest flagged gap — the backtest scoring cross-sectionally while the
dashboard defaulted to sector-neutral — is fixed. The cost: there's no free
source of a ticker's *historical* point-in-time GICS sector, so this
backtest applies each ticker's **current** sector retroactively across the
whole ~4-year window. For a ticker that was reclassified or meaningfully
changed business lines during that window, its earlier quarters are scored
against today's peer group, not its peer group at the time. Over a 4-year
window this is a minor, bounded approximation for most large-caps; it
would NOT be a safe assumption over a multi-decade backtest.

## Bottom line

Still directionally consistent with the research (low beta, strong
risk-adjusted profile — the BAB/QMJ story), and now methodologically
consistent with what the live dashboard actually shows by default. But the
sample is still far too short and this run's data quality was degraded by
live rate-limiting, the standout alpha/Sharpe numbers are still single-
factor/small-sample artifacts, and — per the point raised above — this
backtest validates a replay of the methodology, not an independent test of
it. Section 9.6 of `buffetts_alpha_research.md` ("the honest bottom line")
still applies without modification: a disciplined starting shortlist worth
continuing to track (see `src/journal.py`), not proof.
