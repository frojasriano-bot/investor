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
universe (a default basket of ~50 large-cap US stocks across sectors, or
your own ticker list), click **Run screener**, and browse the ranked
suggestions, factor breakdown chart, and per-stock rationale.

Fundamentals come from Yahoo Finance via `yfinance` (free, no API key) and
are cached locally in `data/fundamentals_cache.json` for 6 hours to avoid
re-querying on every click.

## Project layout

```
research/   academic paper summaries + the methodology derivation
src/        data fetching, scoring engine, rationale generator, universe list
dashboard/  Streamlit app (the UI)
data/       local cache (gitignored-worthy; safe to delete anytime)
notebooks/  scratch space for further exploration / backtesting later
```

## Backtesting

```powershell
python notebooks/backtest_buffett_score.py
```

Reconstructs the Buffett Score quarterly over the last ~4 years (the
longest history free Yahoo Finance data supports) for the default universe,
rebalances a top-10 equal-weighted basket, nets out a flat transaction-cost
assumption, and compares the result against the S&P 500 total return index
— reporting CAGR, volatility, Sharpe, max drawdown, and beta/alpha. Prints
a full list of caveats (survivorship bias, look-ahead bias, a noisier beta
reconstruction than the live screener uses, etc.) with the results; read
them before drawing any conclusions. See `src/backtest.py` for the full
methodology writeup. Results are cached in `data/backtest_cache/` for 7
days; pass `--refresh` to bypass it, or `--tickers AAPL,MSFT,...` to test a
different universe.

## Limitations / honest caveats

- **Backtest is short and illustrative, not proof.** See "Backtesting"
  above — ~4 years / 15 quarters isn't enough data to separate skill from
  noise, and it inherits survivorship bias from reusing today's universe.
- **Free data quality.** `yfinance` fields are sometimes missing, delayed,
  or inconsistent across tickers — treat scores as directional, not precise.
- **Relative, not absolute, scoring.** Z-scores are computed *within your
  chosen universe*. A stock only looks "cheap" or "safe" relative to the
  peers you included, not in some universal sense.
- **No qualitative moat/management judgment.** The real Buffett process also
  weighs competitive moats, management integrity, and circle-of-competence —
  things that aren't in structured financial data. Use this as a
  first-pass filter, not a final answer.

## Possible next steps

- Expand the universe to the full S&P 500 / 1500 automatically.
- Add sector-neutral scoring (z-score within sector, not across the whole
  universe) so e.g. capital-intensive utilities aren't unfairly penalized
  on leverage vs. asset-light software firms.
- Track suggestions over time and journal how they played out.
