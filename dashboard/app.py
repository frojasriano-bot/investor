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

df = st.session_state.scores

if df is None:
    st.info("Configure a universe in the sidebar and click **Run screener** to get started.")
else:
    valid = df.dropna(subset=["BuffettScore"])
    top = valid.head(top_n)

    st.subheader(f"Top {len(top)} suggestions, ranked by Buffett Score")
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
