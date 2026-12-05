"""Computes a 'Buffett Score' per stock from fundamentals data.

Methodology is grounded in ../research/buffetts_alpha_research.md:
four factors (quality/profitability, safety, value/cheapness, capital
discipline), each built from z-scores of several raw metrics, then
averaged into a single composite score.

By default, z-scores are computed within each GICS sector (not across the
whole screened universe), so e.g. capital-intensive utilities aren't
unfairly penalized on leverage/margins against asset-light software firms
just because they're being compared to the wrong peer group. A sector with
too few members to produce a stable estimate (MIN_SECTOR_GROUP_SIZE) falls
back to a universe-wide z-score for that sector instead of forcing a
synthetic peer group on too little data.

This is a research/education tool, not investment advice.
"""
from __future__ import annotations

import pandas as pd

MIN_SECTOR_GROUP_SIZE = 5

# metric -> (factor, higher_is_better)
METRIC_MAP = {
    # Quality / profitability
    "returnOnEquity": ("quality", True),
    "returnOnAssets": ("quality", True),
    "grossMargins": ("quality", True),
    "operatingMargins": ("quality", True),
    "grossProfitability": ("quality", True),
    "earningsGrowth": ("quality", True),
    "revenueGrowth": ("quality", True),
    # Safety
    "debtToEquity": ("safety", False),
    "currentRatio": ("safety", True),
    "beta": ("safety", False),
    # Value / cheapness (inverted: lower multiple = cheaper = better)
    "trailingPE": ("value", False),
    "forwardPE": ("value", False),
    "priceToBook": ("value", False),
    "enterpriseToEbitda": ("value", False),
    "fcfYield": ("value", True),
    # Capital discipline / payout
    "dividendYield": ("payout", True),
    "payoutRatio": ("payout", None),  # handled specially: sweet spot, not monotonic
}

FACTORS = ["quality", "safety", "value", "payout"]


def _zscore(series: pd.Series) -> pd.Series:
    s = series.astype(float)
    mean, std = s.mean(skipna=True), s.std(skipna=True)
    if not std or pd.isna(std) or std == 0:
        return pd.Series(0.0, index=s.index)
    return (s - mean) / std


def _zscore_within_groups(series: pd.Series, groups: pd.Series, min_group_size: int = MIN_SECTOR_GROUP_SIZE) -> pd.Series:
    """Z-score `series` within each value of `groups` (e.g. sector).

    A group smaller than `min_group_size` falls back to a universe-wide
    z-score for its members instead — there isn't enough data in a 3-stock
    sector to say what's "cheap relative to peers" without it being mostly
    noise.
    """
    s = series.astype(float)
    global_z = _zscore(s)
    group_z = s.groupby(groups).transform(_zscore)
    group_sizes = groups.map(groups.value_counts())
    return group_z.where(group_sizes >= min_group_size, global_z)


def _payout_sweet_spot_score(payout_ratio: pd.Series) -> pd.Series:
    """Reward a moderate payout ratio (~20-60%); penalize 0% (nothing
    returned to shareholders) and >100% (paying out more than earned)."""
    def score(x):
        if pd.isna(x):
            return None
        if x <= 0:
            return -1.0
        if x > 1.5:
            return -1.0
        if 0.2 <= x <= 0.6:
            return 1.0
        return 0.0
    return payout_ratio.apply(score)


def build_scores(fundamentals: dict[str, dict], sector_neutral: bool = True) -> pd.DataFrame:
    """fundamentals: {ticker: {field: value}} as returned by data_fetch.fetch_fundamentals.

    sector_neutral: z-score each metric within its GICS sector rather than
    across the whole universe (see module docstring). Set to False to get
    the old universe-wide behavior, e.g. for comparison.

    Returns a DataFrame indexed by ticker with per-factor z-scores, a
    composite BuffettScore, and the raw metrics for display/rationale.
    """
    df = pd.DataFrame.from_dict(fundamentals, orient="index")
    df = df[~df.index.duplicated()]
    if "_error" in df.columns:
        df = df[df["_error"].isna()]

    groups = df["sector"].fillna("Unknown") if sector_neutral and "sector" in df.columns else None

    factor_components: dict[str, list[pd.Series]] = {f: [] for f in FACTORS}

    for metric, (factor, higher_is_better) in METRIC_MAP.items():
        if metric not in df.columns:
            continue
        if metric == "payoutRatio":
            z = _payout_sweet_spot_score(df[metric])
        else:
            z = _zscore_within_groups(df[metric], groups) if groups is not None else _zscore(df[metric])
            if not higher_is_better:
                z = -z
        factor_components[factor].append(z.rename(f"{metric}_z"))

    factor_scores = pd.DataFrame(index=df.index)
    for factor, parts in factor_components.items():
        if parts:
            combined = pd.concat(parts, axis=1)
            factor_scores[f"{factor}_score"] = combined.mean(axis=1, skipna=True)
        else:
            factor_scores[f"{factor}_score"] = 0.0

    factor_scores["BuffettScore"] = factor_scores[[f"{f}_score" for f in FACTORS]].mean(axis=1)

    result = df.join(factor_scores)
    return result.sort_values("BuffettScore", ascending=False)
