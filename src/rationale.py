"""Turns a row of factor scores + raw metrics into a short, plain-language
explanation of why a stock ranked where it did. Keeps the model explainable
rather than a black box.
"""
from __future__ import annotations

import pandas as pd

FACTOR_LABELS = {
    "quality": "Quality / profitability",
    "safety": "Financial safety",
    "value": "Valuation (cheapness)",
    "payout": "Capital discipline / payout",
}


def _fmt_pct(x) -> str:
    return f"{x * 100:.1f}%" if pd.notna(x) else "n/a"


def _fmt_num(x) -> str:
    return f"{x:.2f}" if pd.notna(x) else "n/a"


def explain(row: pd.Series) -> str:
    name = row.get("shortName") or row.name
    lines = [f"**{name}** — Buffett Score: {row['BuffettScore']:.2f} (higher = more Buffett-like)"]

    factor_scores = {f: row.get(f"{f}_score", 0.0) for f in FACTOR_LABELS}
    ranked = sorted(factor_scores.items(), key=lambda kv: kv[1], reverse=True)
    best, worst = ranked[0], ranked[-1]

    lines.append(
        f"- Strongest factor: **{FACTOR_LABELS[best[0]]}** (z-score {best[1]:+.2f})"
    )
    lines.append(
        f"- Weakest factor: **{FACTOR_LABELS[worst[0]]}** (z-score {worst[1]:+.2f})"
    )

    lines.append(
        "- Profitability: ROE {roe}, gross margin {gm}, gross profitability (Novy-Marx) {gp}".format(
            roe=_fmt_pct(row.get("returnOnEquity")),
            gm=_fmt_pct(row.get("grossMargins")),
            gp=_fmt_pct(row.get("grossProfitability")),
        )
    )
    lines.append(
        "- Safety: debt/equity {de}, beta {beta}, current ratio {cr}, interest coverage {ic}x, "
        "earnings volatility {ev}".format(
            de=_fmt_num(row.get("debtToEquity")),
            beta=_fmt_num(row.get("beta")),
            cr=_fmt_num(row.get("currentRatio")),
            ic=_fmt_num(row.get("interestCoverage")),
            ev=_fmt_pct(row.get("earningsVolatility")),
        )
    )
    lines.append(
        "- Valuation: trailing P/E {pe}, P/B {pb}, FCF yield {fcf}".format(
            pe=_fmt_num(row.get("trailingPE")),
            pb=_fmt_num(row.get("priceToBook")),
            fcf=_fmt_pct(row.get("fcfYield")),
        )
    )
    lines.append(
        "- Payout: dividend yield {dy}, payout ratio {pr}, buyback yield {by}".format(
            dy=_fmt_pct(row.get("dividendYield")),
            pr=_fmt_pct(row.get("payoutRatio")),
            by=_fmt_pct(row.get("buybackYield")),
        )
    )

    return "\n".join(lines)
