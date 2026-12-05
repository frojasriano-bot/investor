"""Tracks whether the most recent screener run actually worked.

Written by both the live dashboard (on every "Run screener" click) and the
scheduled cloud automation, so a run that silently degrades or fails
doesn't just disappear into the void - the dashboard surfaces this file's
contents as a status banner, and the scheduled routine uses it to decide
whether a day's data is trustworthy enough to log to the journal.
"""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
HEARTBEAT_FILE = DATA_DIR / "last_run_status.json"
MIN_SUCCESS_FRACTION = 0.5  # below this fraction of tickers with usable data, flag the run as degraded
STALE_AFTER_HOURS = 36  # scheduled runs are weekday-daily; two missed weekdays is worth flagging


def write_heartbeat(
    tickers_attempted: int, tickers_ok: int, new_suggestions_logged: int | None = None, note: str = ""
) -> dict[str, Any]:
    """Write data/last_run_status.json describing the outcome of a screener
    run. Returns the status dict that was written.
    """
    success_fraction = (tickers_ok / tickers_attempted) if tickers_attempted else 0.0
    status = "ok" if success_fraction >= MIN_SUCCESS_FRACTION else "degraded"
    payload = {
        "timestamp": time.time(),
        "run_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "tickers_attempted": tickers_attempted,
        "tickers_ok": tickers_ok,
        "success_fraction": success_fraction,
        "status": status,
        "new_suggestions_logged": new_suggestions_logged,
        "note": note,
    }
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    HEARTBEAT_FILE.write_text(json.dumps(payload, indent=2))
    return payload


def load_heartbeat() -> dict[str, Any] | None:
    """The last written heartbeat, with `is_stale` added (True if older
    than STALE_AFTER_HOURS). Returns None if no run has ever written one.
    """
    if not HEARTBEAT_FILE.exists():
        return None
    try:
        payload = json.loads(HEARTBEAT_FILE.read_text())
    except (json.JSONDecodeError, OSError):
        return None
    age_hours = (time.time() - payload.get("timestamp", 0)) / 3600
    payload["is_stale"] = age_hours > STALE_AFTER_HOURS
    payload["age_hours"] = age_hours
    return payload
