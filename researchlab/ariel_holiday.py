"""Registered Ariel preholiday return reconstruction."""
import hashlib
import json
from pathlib import Path

import exchange_calendars as xc
import numpy as np
import pandas as pd

from .reality_check import stationary_indices

BASE = Path(__file__).resolve().parents[1] / "research/replication_first"
INPUT = BASE / "p24_inputs/author_daily_2021.csv"
DIGEST = "0fd863ed7fbd60ca8a256c6a8e2551ec9f721d47f91cf70a3d6c7ec0bed3ae74"
HOLIDAYS = {"New Year's Day", "Washington's Birthday", "President's Day", "Good Friday",
            "Memorial Day", "July 4th", "Labor Day", "Thanksgiving", "Christmas"}


def event_dates(dates):
    cal = xc.get_calendar("XNYS", start="1962-12-01", end="1987-01-31")
    closures = cal.regular_holidays.holidays("1963-01-01", "1987-01-05", return_name=True)
    return {dates[dates.searchsorted(day) - 1] for day, name in closures.items()
            if name in HOLIDAYS and day.weekday() < 5 and day not in dates}


def gap(totals):
    combined = totals.sum(axis=-2)
    return combined[..., 0] / combined[..., 1] - combined[..., 2] / combined[..., 3]


def summarize(returns, events, expected):
    selected = returns.index.isin(events)
    if sum(selected) != expected or not np.isfinite(returns).all() or (returns <= -1).any():
        raise ValueError("Unexpected event count or return values")
    holiday, other = returns[selected], returns[~selected]
    annual = []
    for _, year in returns.groupby(returns.index.year):
        hit = year.index.isin(events)
        annual.append([year[hit].sum(), hit.sum(), year[~hit].sum(), (~hit).sum()])
    log_holiday = float(np.log1p(holiday).sum())
    log_other = float(np.log1p(other).sum())
    report = {"events": int(sum(selected)), "other_days": len(other),
              "mean_preholiday": float(holiday.mean()), "mean_other": float(other.mean()),
              "mean_gap": float(holiday.mean()-other.mean()),
              "compounded_preholiday": float(np.expm1(log_holiday)),
              "compounded_other": float(np.expm1(log_other)),
              "log_return_share_preholiday": log_holiday / (log_holiday + log_other)}
    return report, np.array(annual)


def evaluate():
    if hashlib.sha256(INPUT.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("Unexpected return archive")
    daily = pd.read_csv(INPUT, index_col="date", parse_dates=True).vwretd
    if not daily.index.is_monotonic_increasing or not daily.index.is_unique:
        raise ValueError("Invalid trading dates")
    events = event_dates(daily.index)
    primary, totals = summarize(daily.loc["1963":"1982"], events, 155)
    later, _ = summarize(daily.loc["1983":"1986"], events, 32)
    idx = stationary_indices(len(totals), 10000, 1 / 3, np.random.default_rng(441))
    ci = np.quantile(gap(totals[idx]), [.025, .975]).tolist()
    primary["paired_interval"] = ci
    return {"historical": primary, "post_test": later, "historical_direction_supported": ci[0] > 0}


if __name__ == "__main__":
    print(json.dumps(evaluate(), indent=2))
