"""Terminal-only scorer for the prospective SPY/IEF allocation test."""
import argparse
import json
from pathlib import Path

import exchange_calendars as xc
import numpy as np
import pandas as pd

from .allocation_forward_capture import CACHE, END, START, SYMBOLS
from .allocation_quote_replay import replay
from .reality_check import stationary_indices


def sessions():
    cal = xc.get_calendar("XNYS", start=START, end=END)
    return cal, cal.sessions_in_range(START, END)


def load_sessions(dates, folder):
    closes, quotes = [], {}
    for day in dates:
        path = folder / f"{day}.json"
        if not path.is_file():
            raise ValueError(f"Missing captured session: {day}")
        row = json.loads(path.read_text(encoding="utf-8"))
        if row["date"] != day or row["feed"] != "sip":
            raise ValueError(f"Unexpected capture identity: {day}")
        closes.append([row["raw_closes"][s] for s in SYMBOLS])
        quotes[day] = tuple(row["quotes"][s] for s in SYMBOLS)
    closes = np.asarray(closes)
    if not np.isfinite(closes).all() or not (closes > 0).all():
        raise ValueError("Invalid close marks")
    return closes, quotes


def evaluate(now, folder, actions_path):
    cal, calendar = sessions()
    if now <= cal.session_close(calendar[-1]):
        raise ValueError("The registered forward window has not ended")
    dates = [day.date().isoformat() for day in calendar]
    closes, quotes = load_sessions(dates, folder)
    actions = json.loads(actions_path.read_text(encoding="utf-8"))
    if actions["session_window"] != [dates[0], dates[-1]] or not actions["split_audit_complete"]:
        raise ValueError("Corporate action coverage is not reconciled")
    distributions = tuple(actions["distributions"][s] for s in SYMBOLS)
    for history in distributions:
        for day, row in history.items():
            if day not in quotes or row["payable_date"] < day or not np.isfinite(row["rate"]) or row["rate"] <= 0:
                raise ValueError(f"Invalid distribution: {day}")
    if actions["splits"]:
        raise ValueError("Share split handling requires a registered accounting amendment")

    years = (calendar[-1] - calendar[0]).days / 365.25
    samples = stationary_indices(len(dates), 10000, 1 / 21, np.random.default_rng(397))
    results = {}
    for bps in (5, 15):
        requested = set()

        def quote_pair(day):
            requested.add(day)
            return quotes[day]

        band, candidate = replay(dates, closes, distributions, quote_pair, bps / 10000, True)
        monthly, benchmark = replay(dates, closes, distributions, quote_pair, bps / 10000, False)
        paired = np.diff(np.log(candidate / benchmark))
        growth = float(paired.sum() / years)
        lo, hi = np.quantile(paired[samples].sum(axis=1) / years, [.025, .975]).tolist()
        coverage = sum(all(q is not None for q in quotes[d]) for d in requested) / len(requested)
        for result, curve in ((band, candidate), (monthly, benchmark)):
            result["net_cagr"] = float((curve[-1] / curve[0]) ** (1 / years) - 1)
        results[str(bps)] = {"band": band, "monthly": monthly, "annual_log_growth_gap": growth,
                             "paired_interval": [lo, hi], "action_quote_coverage": coverage}
    stress = results["15"]
    evidence = (len(dates) >= 240 and stress["action_quote_coverage"] >= .95
                and stress["annual_log_growth_gap"] >= .005 and stress["paired_interval"][0] > 0)
    return {"sessions": len(dates), "results": results, "eligible_for_review": {
        str(tier): bool(evidence and stress["band"]["drawdown"] <= tier)
        for tier in (.5, .3, .2)
    }}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reconciled_actions", type=Path)
    args = parser.parse_args()
    print(json.dumps(evaluate(pd.Timestamp.now(tz="UTC"), CACHE, args.reconciled_actions), indent=2))
