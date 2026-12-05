"""Real academic factor return series, for a genuine multi-factor alpha.

research/backtest_findings.md already flags that the backtest's reported
"alpha" is a single-factor (market-only, CAPM) figure that overstates the
edge relative to the actual *Buffett's Alpha* paper's multi-factor
(BAB + QMJ -controlled) alpha, which lands near zero. This module fetches
the real thing instead of a proxy:

- AQR Capital Management's own published Betting-Against-Beta (BAB) and
  Quality-Minus-Junk (QMJ) US equity factor series - the EXACT factors the
  Buffett's Alpha paper regresses Berkshire against. Free, no API key,
  updated monthly by AQR.
- Fama-French's 5-factor data (Mkt-RF, SMB, HML, RMW, CMA, RF) from Ken
  French's Data Library, for the market factor and risk-free rate.

Both sources are the same ones research/buffetts_alpha_research.md already
cites (sections 1, 2, 3, 8.4) - this isn't a new methodology, it's finally
using the real factors instead of approximating with CAPM alone.
"""
from __future__ import annotations

import io
import time
import zipfile
from pathlib import Path
from typing import Any

import numpy as np
import openpyxl
import pandas as pd
import requests

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
CACHE_FILE = DATA_DIR / "factors_cache.pkl"
CACHE_TTL_SECONDS = 30 * 24 * 60 * 60  # these update ~monthly; 30 days is plenty

AQR_BAB_URL = "https://www.aqr.com/-/media/AQR/Documents/Insights/Data-Sets/Betting-Against-Beta-Equity-Factors-Monthly.xlsx"
AQR_QMJ_URL = "https://www.aqr.com/-/media/AQR/Documents/Insights/Data-Sets/Quality-Minus-Junk-Factors-Monthly.xlsx"
FF5_URL = "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/F-F_Research_Data_5_Factors_2x3_CSV.zip"
_HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; buffett-alpha-bot research tool)"}


def _parse_aqr_sheet(content: bytes, sheet_name: str, column: str = "USA") -> pd.Series:
    wb = openpyxl.load_workbook(io.BytesIO(content), read_only=True, data_only=True)
    ws = wb[sheet_name]
    rows = list(ws.iter_rows(values_only=True))
    header_idx = next(i for i, r in enumerate(rows) if r and r[0] == "DATE")
    header = rows[header_idx]
    col_idx = header.index(column)
    dates, values = [], []
    for r in rows[header_idx + 1:]:
        if r[0] is None:
            continue
        dates.append(pd.to_datetime(r[0]))
        values.append(r[col_idx])
    # a handful of cells in these sheets are "" rather than a number or
    # None (observed in the QMJ USA column) - coerce rather than crash.
    return pd.Series(pd.to_numeric(values, errors="coerce"), index=pd.DatetimeIndex(dates)).dropna()


def _fetch_ff5() -> pd.DataFrame:
    resp = requests.get(FF5_URL, headers=_HEADERS, timeout=30)
    resp.raise_for_status()
    zf = zipfile.ZipFile(io.BytesIO(resp.content))
    text = zf.read(zf.namelist()[0]).decode("utf-8", errors="ignore")
    lines = text.splitlines()
    start = next(i for i, l in enumerate(lines) if l.strip().startswith(",Mkt-RF"))
    end = next(i for i, l in enumerate(lines) if "Annual Factors" in l)
    df = pd.read_csv(io.StringIO("\n".join(lines[start:end])))
    df.columns = [c.strip() for c in df.columns]
    df = df.rename(columns={df.columns[0]: "date"})
    df["date"] = df["date"].astype(str).str.strip()
    df = df[df["date"].str.len() == 6]  # drop any stray/blank rows before the YYYYMM data starts
    df["date"] = pd.to_datetime(df["date"], format="%Y%m")
    df = df.set_index("date")
    for c in ["Mkt-RF", "SMB", "HML", "RMW", "CMA", "RF"]:
        df[c] = df[c].astype(float) / 100.0
    return df


def fetch_monthly_factors(force_refresh: bool = False) -> pd.DataFrame:
    """Monthly decimal returns for Mkt-RF, SMB, HML, RMW, CMA, RF
    (Fama-French) and BAB, QMJ (AQR, US equities), aligned on a common
    month-end DatetimeIndex. Cached for 30 days; falls back to a stale
    cache (or raises a readable RuntimeError if none exists) on fetch
    failure, same pattern as src/universe.py's S&P 500 list fetch.
    """
    if not force_refresh and CACHE_FILE.exists():
        try:
            cached = pd.read_pickle(CACHE_FILE)
            if time.time() - cached["_fetched_at"] < CACHE_TTL_SECONDS:
                return cached["data"]
        except Exception:
            pass

    try:
        ff5 = _fetch_ff5()
        bab_resp = requests.get(AQR_BAB_URL, headers=_HEADERS, timeout=30)
        bab_resp.raise_for_status()
        bab = _parse_aqr_sheet(bab_resp.content, "BAB Factors").rename("BAB")
        qmj_resp = requests.get(AQR_QMJ_URL, headers=_HEADERS, timeout=30)
        qmj_resp.raise_for_status()
        qmj = _parse_aqr_sheet(qmj_resp.content, "QMJ Factors").rename("QMJ")
    except Exception as exc:
        if CACHE_FILE.exists():
            return pd.read_pickle(CACHE_FILE)["data"]
        raise RuntimeError(f"Couldn't fetch academic factor data (AQR/Ken French): {exc}") from exc

    bab.index = bab.index.to_period("M").to_timestamp("M")
    qmj.index = qmj.index.to_period("M").to_timestamp("M")
    ff5.index = ff5.index.to_period("M").to_timestamp("M")
    combined = ff5.join([bab, qmj], how="inner")

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    pd.to_pickle({"_fetched_at": time.time(), "data": combined}, CACHE_FILE)
    return combined


def quarterly_factor_returns(monthly: pd.DataFrame, rebalance_dates: list[pd.Timestamp]) -> pd.DataFrame:
    """Compound monthly factor returns into the same quarterly periods as
    the backtest's own rebalance_dates (bucketed by calendar quarter, not
    by exact date comparison - rebalance_dates are snapped to the nearest
    trading day, e.g. 2022-12-30, not the calendar quarter-end itself, so
    a literal `index <= date` comparison would drop the quarter's last
    month)."""
    monthly_quarters = monthly.index.to_period("Q")
    out = {}
    for i, date in enumerate(rebalance_dates):
        if i == 0:
            out[date] = {c: 0.0 for c in monthly.columns}
            continue
        q = pd.Timestamp(date).to_period("Q")
        window = monthly[monthly_quarters == q]
        out[date] = ((1 + window).prod() - 1).to_dict() if len(window) else {c: np.nan for c in monthly.columns}
    return pd.DataFrame(out).T


def multi_factor_alpha(
    strategy_returns: pd.Series, factors: pd.DataFrame, factor_cols: tuple[str, ...] = ("Mkt-RF", "BAB", "QMJ")
) -> dict[str, Any]:
    """OLS-regress the strategy's excess return (over RF) on `factor_cols`.

    Only ~14 quarterly points are available after dropping the placeholder
    quarter - with an intercept plus len(factor_cols) regressors, degrees
    of freedom are thin (e.g. 4 params on 14 points = 10 residual df).
    Treat this as a directional cross-check against the single-factor CAPM
    alpha, not a precise estimate - same small-sample caveat as everything
    else in this backtest, just more acute with more parameters to fit.
    """
    df = factors.copy()
    df["strategy"] = strategy_returns
    df = df.dropna(subset=["strategy", "RF", *factor_cols])
    excess = df["strategy"] - df["RF"]

    X = np.column_stack([np.ones(len(df))] + [df[c].values for c in factor_cols])
    y = excess.values
    coefs, _, _, _ = np.linalg.lstsq(X, y, rcond=None)
    y_hat = X @ coefs
    ss_res = float(np.sum((y - y_hat) ** 2))
    ss_tot = float(np.sum((y - y.mean()) ** 2))

    return {
        "n_obs": len(df),
        "n_params": len(factor_cols) + 1,
        "annualized_alpha": coefs[0] * 4,
        "betas": dict(zip(factor_cols, coefs[1:])),
        "r_squared": (1 - ss_res / ss_tot) if ss_tot else float("nan"),
    }
