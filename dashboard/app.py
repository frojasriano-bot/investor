"""Buffett Alpha Bot — Streamlit dashboard.

A research/screener tool that ranks stocks on Buffett-style factors
(quality, safety, valuation, capital discipline) derived from the academic
literature summarized in ../research/buffetts_alpha_research.md.

NOT investment advice. No trades are placed; this only displays a ranked
watchlist with explainable rationale for further research.

Run with:  streamlit run dashboard/app.py
"""
import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.data_fetch import fetch_fundamentals
from src.heartbeat import load_heartbeat, write_heartbeat
from src.journal import evaluate_journal, load_journal, log_suggestions, summarize
from src.paper_investor import simulate_paper_investor
from src.rationale import explain
from src.scoring import FACTORS, build_scores
from src.universe import DEFAULT_UNIVERSE, fetch_sp500_tickers

st.set_page_config(page_title="Buffett Alpha Bot", page_icon="📈", layout="wide")

st.title("📈 Buffett Alpha Bot")
st.caption(
    "A rules-based screener that ranks stocks on the factors academic research "
    "attributes to Warren Buffett's long-run outperformance: quality/profitability, "
    "financial safety, valuation, and capital discipline. Educational research tool "
    "only — **not investment advice.**"
)

_hb = load_heartbeat()
if _hb is not None:
    _when = _hb["run_at_utc"]
    if _hb["status"] != "ok":
        st.error(
            f"⚠️ Last run ({_when}) was **degraded**: only {_hb['tickers_ok']}/{_hb['tickers_attempted']} "
            "tickers returned usable data. Results from that run (including any automated journal "
            "entries) may be unreliable."
        )
    elif _hb["is_stale"]:
        st.warning(
            f"⚠️ Last recorded run was {_hb['age_hours']:.0f} hours ago ({_when}) — the scheduled "
            "automation may have stopped running. Check the routine at claude.ai/code/routines."
        )
    else:
        st.caption(f"✅ Last run: {_when} — {_hb['tickers_ok']}/{_hb['tickers_attempted']} tickers OK")

with st.sidebar:
    st.header("Universe")
    universe_choice = st.radio(
        "Universe",
        ["Default (54 large-cap stocks)", "Full S&P 500 (slower)", "Custom list"],
        index=0,
    )
    force_refresh = st.checkbox("Force refresh data (ignore cache)", value=False)

    if universe_choice == "Default (54 large-cap stocks)":
        tickers = DEFAULT_UNIVERSE
    elif universe_choice == "Full S&P 500 (slower)":
        st.caption(
            "Scrapes the current constituent list from Wikipedia (cached 24h), "
            "then fetches fundamentals for ~500 tickers concurrently — expect "
            "this to take a couple of minutes on first run."
        )
        try:
            tickers = fetch_sp500_tickers(force_refresh=force_refresh)
        except RuntimeError as exc:
            st.error(str(exc))
            tickers = []
    else:
        raw = st.text_area(
            "Enter tickers, comma-separated",
            value="AAPL, MSFT, KO, JNJ, BRK-B",
        )
        tickers = [t.strip().upper() for t in raw.split(",") if t.strip()]

    top_n = st.slider("Show top N suggestions", 5, 100, 15)
    sector_neutral = st.checkbox(
        "Sector-neutral scoring (recommended)",
        value=True,
        help=(
            "Z-score each metric within its GICS sector instead of across "
            "the whole universe, so capital-intensive sectors (utilities, "
            "energy) aren't unfairly penalized on leverage/margins against "
            "asset-light sectors (software). Sectors with too few stocks "
            "in your chosen universe fall back to universe-wide scoring."
        ),
    )
    run = st.button("Run screener", type="primary", disabled=not tickers)

    st.divider()
    st.markdown(
        "**Methodology:** see `research/buffetts_alpha_research.md` for the "
        "academic basis (Frazzini-Kabiller-Pedersen *Buffett's Alpha*, "
        "Frazzini-Pedersen *Betting Against Beta*, Asness-Frazzini-Pedersen "
        "*Quality Minus Junk*, Novy-Marx gross profitability, Fama-French value)."
    )

if "scores" not in st.session_state:
    st.session_state.scores = None

if run:
    with st.spinner(f"Fetching fundamentals for {len(tickers)} tickers..."):
        fundamentals = fetch_fundamentals(tickers, force_refresh=force_refresh)
        st.session_state.scores = build_scores(fundamentals, sector_neutral=sector_neutral)
        tickers_ok = sum(1 for d in fundamentals.values() if "_error" not in d)
        write_heartbeat(tickers_attempted=len(tickers), tickers_ok=tickers_ok, note="manual dashboard run")

df = st.session_state.scores

if df is None:
    st.info("Configure a universe in the sidebar and click **Run screener** to get started.")
else:
    valid = df.dropna(subset=["BuffettScore"])
    top = valid.head(top_n)
    n_excluded = len(df) - len(valid)

    st.subheader(f"Top {len(top)} suggestions, ranked by Buffett Score")
    if n_excluded:
        st.caption(
            f"{n_excluded} of {len(df)} tickers excluded: not enough underlying data "
            "(fewer than half of a factor's metrics present) to score reliably."
        )
    display_cols = {
        "shortName": "Name",
        "sector": "Sector",
        "BuffettScore": "Buffett Score",
        "quality_score": "Quality",
        "safety_score": "Safety",
        "value_score": "Value",
        "payout_score": "Payout",
    }
    table = top[list(display_cols.keys())].rename(columns=display_cols)
    st.dataframe(
        table.style.format(
            {c: "{:.2f}" for c in ["Buffett Score", "Quality", "Safety", "Value", "Payout"]}
        ),
        use_container_width=True,
    )

    fig = px.bar(
        top.reset_index().rename(columns={"index": "Ticker"}),
        x="Ticker",
        y="BuffettScore",
        color="sector",
        title="Buffett Score by ticker",
    )
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Why did it rank here? (select a ticker)")
    pick = st.selectbox("Ticker", options=list(top.index))
    if pick:
        st.markdown(explain(top.loc[pick]))

    with st.expander("Show raw data / factor scores for full universe"):
        st.dataframe(df, use_container_width=True)

    peer_group = "its sector" if sector_neutral else "the chosen universe"
    st.caption(
        f"Scores are z-scores relative to {peer_group}, not absolute "
        "guarantees of quality — a stock can only look 'safe' or 'cheap' "
        "relative to the peers you included. Data via Yahoo Finance (yfinance); "
        "fields are sometimes missing or delayed. Always do your own research."
    )

    if st.button("📓 Log these suggestions to the journal"):
        n_new = log_suggestions(df, top_n)
        st.success(f"Logged {n_new} new suggestion(s). Re-logging the same ticker on the same day is a no-op.")

st.divider()
st.header("📓 Suggestion journal")
st.caption(
    "Tracks what the screener suggested over time and how those tickers actually "
    "performed since — not a real portfolio (no position sizing, no costs, no "
    "guarantee you'd have bought at the logged price)."
)
journal = load_journal()
if journal.empty:
    st.info(
        "No suggestions logged yet. Run the screener above and click "
        "**Log these suggestions to the journal** to start tracking."
    )
else:
    with st.spinner("Checking how logged suggestions have performed since..."):
        evaluated = evaluate_journal(journal)
    stats = summarize(evaluated)
    if stats["n"] > 0:
        c1, c2, c3 = st.columns(3)
        c1.metric("Win rate vs. S&P 500", f"{stats['win_rate']:.0%}")
        c2.metric("Avg. return since logged", f"{stats['avg_return']:.1%}")
        c3.metric("Avg. excess return vs. S&P 500", f"{stats['avg_excess_return']:+.1%}")
    else:
        st.caption("All logged suggestions are too recent (0 trading days) to measure a return yet.")

    display_cols = {
        "date": "Logged", "ticker": "Ticker", "shortName": "Name", "sector": "Sector",
        "BuffettScore": "Score", "price_at_log": "Price then", "current_price": "Price now",
        "return_since_logged": "Return", "benchmark_return": "S&P 500 return",
        "excess_return": "Excess", "days_held": "Days",
    }
    display = evaluated[list(display_cols.keys())].rename(columns=display_cols).sort_values("Logged", ascending=False)
    st.dataframe(
        display.style.format({
            "Score": "{:.2f}", "Price then": "{:.2f}", "Price now": "{:.2f}",
            "Return": "{:+.1%}", "S&P 500 return": "{:+.1%}", "Excess": "{:+.1%}",
        }, na_rep="n/a"),
        use_container_width=True,
    )

    st.subheader("💰 Simulated paper portfolio")
    st.caption(
        "A hypothetical investor who actually acted on this journal: starts with "
        "$10,000, fully rebalances into an equal-weight basket of whatever was "
        "logged each day, and holds between log dates. No transaction costs, "
        "slippage, tax, or partial shares modeled — this compounds through "
        "rebalances to answer \"what would $10,000 be worth today,\" which the "
        "per-ticker table above can't (it's pseudo-replicated day-to-day if the "
        "same ticker keeps getting re-logged — see research/backtest_findings.md)."
    )
    try:
        with st.spinner("Simulating the paper portfolio..."):
            sim = simulate_paper_investor(journal, initial_capital=10_000.0)
        c1, c2, c3 = st.columns(3)
        c1.metric("Simulated value today", f"${sim['final_value']:,.0f}", f"{sim['total_return']:+.1%}")
        c2.metric("S&P 500, same period", f"${sim['benchmark_final_value']:,.0f}" if sim["benchmark_final_value"] else "n/a",
                  f"{sim['benchmark_total_return']:+.1%}" if sim["benchmark_total_return"] is not None else None)
        c3.metric("Rebalances", sim["n_rebalances"])
        st.dataframe(
            sim["history"].rename(columns={"date": "Date", "portfolio_value": "Value", "holdings": "Holdings"})
            .style.format({"Value": "${:,.2f}"}),
            use_container_width=True,
        )
    except ValueError:
        st.caption("Not enough journal history yet to simulate a paper portfolio.")
