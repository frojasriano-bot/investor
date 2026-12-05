# Buffett Alpha Bot

A research/screener tool that ranks stocks on the factors academic research
attributes to Warren Buffett's long-run outperformance, and explains each
suggestion in plain language.

**This is an educational research tool. It does not place trades, connect to
any brokerage, or constitute investment advice.**

## Why these factors?

See [`research/buffetts_alpha_research.md`](research/buffetts_alpha_research.md)
for the full write-up. In short, the paper *Buffett's Alpha* (Frazzini,
Kabiller & Pedersen, 2018) finds that once you control for two specific,
replicable factors — **Betting-Against-Beta** (safe, low-volatility stocks)
and **Quality-Minus-Junk** (profitable, safe, growing, high-payout
companies) — plus Buffett's use of cheap leverage, his "alpha" largely
disappears statistically. His edge is a disciplined, decades-long tilt
toward **safe, high-quality, cheap stocks**, not unexplainable genius.

This project implements a four-factor **Buffett Score**:

1. **Quality / profitability** — ROE, ROA, margins, Novy-Marx gross profitability
2. **Safety** — low debt/equity, low beta, healthy current ratio
3. **Value** — low P/E, P/B, EV/EBITDA; high FCF yield
4. **Capital discipline / payout** — sensible dividend/payout policy

Each stock gets z-scored on every metric relative to the chosen universe,
averaged into four factor scores, then averaged again into one composite
**Buffett Score**. The dashboard shows the breakdown and a written rationale
so every suggestion is explainable.

## Setup

```powershell
cd buffett-alpha-bot
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Run the dashboard

```powershell
streamlit run dashboard/app.py
```

This opens a local web page (usually `http://localhost:8501`). Pick a
universe — a default basket of ~54 large-cap US stocks across sectors, the
**full S&P 500** (scraped live from Wikipedia, cached 24h, fetched
concurrently), or your own ticker list — click **Run screener**, and browse
the ranked suggestions, factor breakdown chart, and per-stock rationale.
**Sector-neutral scoring** is on by default (z-score within each stock's
GICS sector, not across the whole universe), so capital-intensive sectors
like utilities aren't unfairly penalized against asset-light ones; toggle
it off to compare against the old universe-wide behavior.

A status banner at the top shows whether the most recent run (yours, or the
scheduled automation below) actually got usable data — see "Reliability"
below.

Fundamentals come from Yahoo Finance via `yfinance` (free, no API key) and
are cached locally in `data/fundamentals_cache.json` for 6 hours to avoid
re-querying on every click.

## Suggestion journal

Click **Log these suggestions to the journal** after a run to append the
current top-N picks (with their score and price) to
`data/suggestion_journal.csv`. The dashboard's journal section then reports
how each logged ticker has actually performed since, against the S&P 500
total return index — win rate, average return, average excess return. See
`src/journal.py`. This is a record of what the screener suggested and how
it played out, not a real portfolio (no position sizing, no costs, no
guarantee you'd have bought at the logged price) — and not a substitute
for the backtest's hundreds of overlapping daily entries being a weaker
statistical signal than they might look like at a glance.

## Scheduled automation

A Claude Code cloud routine runs this screener on the full S&P 500 every
weekday morning, logs the top 15 to the journal, and commits the result
back to this repo — so the journal accumulates without anyone needing to
click the button. It only logs a day's results if at least half the
universe returned usable data that day (see "Reliability"); otherwise it
still records *that* in the heartbeat, skips the journal, and reports the
run as degraded. Manage it at `claude.ai/code/routines`.

## Reliability

`src/heartbeat.py` records the outcome of every run (manual or scheduled)
to `data/last_run_status.json`: tickers attempted, tickers that actually
returned usable data, and a resulting ok/degraded status. The dashboard
banner reads this file so a bad day — Yahoo rate-limiting, a schema
change, a network blip — is visible instead of silently producing a
plausible-looking but garbage-in ranking. A banner also appears if the
scheduled routine hasn't reported in over 36 hours (two missed weekdays),
in case the automation itself stopped running.

## Testing

```powershell
pytest tests/
```

Covers the core scoring math (`_zscore`, sector-neutral z-scoring and its
small-sector fallback, the payout sweet-spot rule, the minimum-data-
coverage floor), the negative-book-equity guard in the backtester, and
`performance_report`'s CAGR/vol/Sharpe/drawdown/beta/alpha math against
hand-calculated values. Not exhaustive, but covers the parts that would
fail silently (wrong number, not a crash) rather than loudly.

## Project layout

```
research/   academic paper summaries + the methodology derivation
src/        data fetching, scoring engine, rationale generator, universe
            list, backtester, suggestion journal, run-health heartbeat
dashboard/  Streamlit app (the UI)
tests/      pytest suite for the scoring and backtest math
data/       local cache (gitignored-worthy; safe to delete anytime) -
            EXCEPT data/suggestion_journal.csv, which is the actual
            suggestion history, not a disposable cache
notebooks/  the backtest runner script
```

## Backtesting

```powershell
python notebooks/backtest_buffett_score.py             # default 54-stock universe
python notebooks/backtest_buffett_score.py --sp500      # full S&P 500
```

Reconstructs the Buffett Score quarterly over the last ~4 years (the
longest history free Yahoo Finance data supports), rebalances a top-10
equal-weighted basket, nets out a flat transaction-cost assumption, and
compares the result against the S&P 500 total return index — reporting
CAGR, volatility, Sharpe, max drawdown, and beta/alpha. **Sector-neutral by
default**, matching the live dashboard (pass `--no-sector-neutral` for the
old universe-wide comparison) — since there's no free source of a ticker's
*historical* sector, today's sector is applied retroactively across the
window, which is one of several caveats printed with every run (survivorship
bias, look-ahead bias, a noisier beta reconstruction than the live screener
uses, etc.) — read them before drawing any conclusions. See
[`research/backtest_findings.md`](research/backtest_findings.md) for the
full-S&P-500 results and their interpretation, and `src/backtest.py` for
the methodology writeup. Results are cached in `data/backtest_cache/` for 7
days; pass `--refresh` to bypass it, or `--tickers AAPL,MSFT,...` to test a
different universe.

## Limitations / honest caveats

- **Backtest is short and illustrative, not proof.** See "Backtesting"
  above — ~4 years / 15 quarters isn't enough data to separate skill from
  noise, and it inherits survivorship bias from reusing today's universe.
  It's also not an *independent* validation: the backtester imports the
  same scoring code the live screener uses, so it's a replay of the
  already-settled methodology over the one window available, not a
  held-out test of it.
- **The name is doing more work than the implementation has earned.** This
  is an equal-weighted four-factor z-score composite on free, unaudited
  data — "Buffett Score" borrows real credibility; don't let the name make
  a suggestion feel more authoritative than the number behind it is.
- **The underlying factors (BAB, QMJ) are now crowded.** They're
  commercial AQR products and the basis of numerous "quality"/"low-vol"
  ETFs — a decade-plus after publication, the realistic expected edge for
  a retail user today is smaller than the original academic backtests, and
  plausibly smaller than this project's own backtest suggests.
- **Free data quality, demonstrated live.** `yfinance`/Yahoo fields are
  sometimes missing, delayed, inconsistent, or rate-limited mid-run — this
  happened during this project's own backtest development (see
  `research/backtest_findings.md`). The heartbeat/banner system (above)
  exists because of this, not hypothetically.
- **Relative, not absolute, scoring.** Z-scores are computed *within your
  chosen universe* (or sector). A stock only looks "cheap" or "safe"
  relative to the peers you included, not in some universal sense.
- **No qualitative moat/management judgment.** The real Buffett process also
  weighs competitive moats, management integrity, and circle-of-competence —
  things that aren't in structured financial data. Use this as a
  first-pass filter, not a final answer.
- **This strategy needs patience the tooling doesn't encourage.** The
  research basis for this project explicitly argues the edge requires
  multi-year patience through underperformance (see
  `research/buffetts_alpha_research.md` §8.6, §9.6) — but a dashboard with
  a re-run button and a daily-updating journal makes it easy to chase the
  current top-10 instead. Worth sitting with before treating any single
  day's ranking as actionable.

## Possible next steps

- Reconstruct historical point-in-time sector membership for the
  backtest, instead of applying each ticker's current sector retroactively.
- Add buyback yield to the payout factor and interest coverage / earnings
  volatility to safety — currently the closest the implementation gets to
  the research doc's fuller definitions of those factors (see §9.5 of the
  research doc for the full list of what's intentionally not implemented).
- A multi-factor (not single-factor CAPM) alpha decomposition for the
  backtest, so the alpha/Sharpe figures are comparable to the original
  papers' methodology instead of overstating the edge.
