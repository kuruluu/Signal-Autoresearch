"""Replay the registered WTI commercial pressure exploratory diagnostic."""
import argparse
from bisect import bisect_right
from datetime import date, datetime, timedelta
import hashlib
import json
from pathlib import Path
from statistics import median
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

import numpy as np

from paperlab.broker import Alpaca
from researchlab.research_review import read_records, require_review_complete

BASE = Path("research/replication_first")
OUT = BASE / "cot_hedging_pressure_audit"
START, END = "2013-01-01", "2023-12-31"
SPLIT = "2020-04-29"
EXCLUSIONS = (
    ("2013-10-01", "2013-11-05"), ("2015-06-30", "2015-06-30"),
    ("2018-12-24", "2019-02-26"), ("2020-12-21", "2020-12-21"),
    ("2021-06-15", "2021-06-15"), ("2023-01-31", "2023-03-14"),
)


def read_json(url):
    with urlopen(Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=20) as response:
        return json.load(response)


def capture():
    cot_url = "https://publicreporting.cftc.gov/resource/6dca-aqww.json?" + urlencode({
        "$select": "report_date_as_yyyy_mm_dd,comm_positions_long_all,comm_positions_short_all,open_interest_all",
        "$where": ("cftc_contract_market_code='067651' AND "
                   "report_date_as_yyyy_mm_dd between '2010-01-01' and '2023-12-31'"),
        "$order": "report_date_as_yyyy_mm_dd", "$limit": 1000,
    })
    reports = read_json(cot_url)
    dates = [row["report_date_as_yyyy_mm_dd"][:10] for row in reports]
    if len(dates) != 730 or dates != sorted(set(dates)) or not all("2010-01-01" <= d <= END for d in dates):
        raise ValueError("Unexpected CFTC archive coverage")
    pressure = {
        day: (int(row["comm_positions_short_all"]) - int(row["comm_positions_long_all"]))
        / int(row["open_interest_all"])
        for day, row in zip(dates, reports)
    }
    broker = Alpaca("sip")
    sessions = [row["date"] for row in broker.calendar(START, END)]
    bars = broker.request("/v2/stocks/bars", dict(
        symbols="USO", timeframe="1Day", start="2016-01-01", end=END,
        adjustment="raw", feed="sip", limit=10000,
    ), data=True)
    raw = {row["t"][:10]: row["o"] for row in bars["bars"]["USO"]}
    if bars.get("next_page_token") or len(raw) != len(bars["bars"]["USO"]):
        raise ValueError("Unexpected Alpaca bar pagination or duplicates")
    actions = broker.request("/v1/corporate-actions", dict(
        symbols="USO", start=START, end=END, types="cash_dividend,forward_split,reverse_split",
        limit=1000,
    ), data=True)
    action_types = {key: values for key, values in actions["corporate_actions"].items() if values}
    splits = action_types.get("reverse_splits", [])
    if (actions.get("next_page_token") or set(action_types) != {"reverse_splits"} or len(splits) != 1
            or (splits[0]["ex_date"], splits[0]["old_rate"], splits[0]["new_rate"]) != (SPLIT, 8, 1)):
        raise ValueError("Corporate actions differ from registered coverage audit")
    early_url = ("https://query1.finance.yahoo.com/v8/finance/chart/USO?"
                 "period1=1356998400&period2=1454284800&interval=1d&events=div%2Csplits")
    early = read_json(early_url)["chart"]["result"][0]
    early_dates = [datetime.fromtimestamp(t, ZoneInfo("America/New_York")).date().isoformat()
                   for t in early["timestamp"]]
    if (early_dates != sorted(set(early_dates)) or early.get("events")
            or not all(START <= d <= "2016-01-31" for d in early_dates)):
        raise ValueError("Unexpected early feed dates or corporate actions")
    early_open = {d: round(p / 8, 2) for d, p in
                  zip(early_dates, early["indicators"]["quote"][0]["open"], strict=True)}
    overlap = sorted(raw.keys() & early_open.keys())
    if len(overlap) != 19 or any(abs(early_open[d] - raw[d]) > 0.0101 for d in overlap):
        raise ValueError("Early opens did not reconcile")
    raw = {**{d: p for d, p in early_open.items() if d < "2016-01-01"}, **raw}
    if (sessions != sorted(set(sessions)) or set(raw) != set(sessions)
            or not all(START <= d <= END for d in sessions)
            or not all(np.isfinite(p) and p > 0 for p in raw.values())):
        raise ValueError("USO calendar or price coverage invalid")
    adjusted = {d: p * (8 if d < SPLIT else 1) for d, p in raw.items()}
    return {"pressure": pressure, "split_neutral_open": adjusted, "sources": [cot_url, early_url]}


def evaluate(inputs, lag):
    positions = inputs["pressure"]
    opens = inputs["split_neutral_open"]
    sessions = sorted(opens)
    dates = sorted(positions)
    flags = {}
    history = []
    for day in dates:
        if any(start <= day <= end for start, end in EXCLUSIONS):
            continue
        if len(history) >= 52:
            flags[day] = positions[day] > median(history[-52:])
        history.append(positions[day])

    def endpoint(day):
        cutoff = (date.fromisoformat(day) + timedelta(days=lag)).isoformat()
        i = bisect_right(sessions, cutoff)
        return sessions[i] if i < len(sessions) else None

    rows = {}
    for day, next_day in zip(dates, dates[1:] + [None]):
        if day < START:
            continue
        pair = None
        if day in flags and next_day in flags:
            entry, exit_date = endpoint(day), endpoint(next_day)
            if entry and exit_date and entry < exit_date:
                pair = flags[day], opens[exit_date] / opens[entry] - 1
        rows[day] = pair
    result = {}
    for label, start, end in (("pooled", START, END), ("2013-2019", START, "2019-12-31"),
                              ("2020-2023", "2020-01-01", END)):
        sample = [pair for day, pair in rows.items() if start <= day <= end]
        high = np.array([p[1] if p and p[0] else np.nan for p in sample])
        low = np.array([p[1] if p and not p[0] else np.nan for p in sample])
        n = len(sample)
        rng = np.random.default_rng(593)
        starts = rng.integers(n, size=(10000, (n + 3) // 4))
        index = ((starts[:, :, None] + np.arange(4)) % n).reshape(10000, -1)[:, :n]
        draws = np.nanmean(high[index], axis=1) - np.nanmean(low[index], axis=1)
        n_high, n_low = int(np.isfinite(high).sum()), int(np.isfinite(low).sum())
        result[label] = dict(nominal=n, high=n_high, low=n_low, coverage=(n_high + n_low)/n,
                             high_mean=float(np.nanmean(high)), low_mean=float(np.nanmean(low)),
                             spread=float(np.nanmean(high)-np.nanmean(low)),
                             interval95=np.nanquantile(draws, [.025, .975]).tolist())
    result["coverage_pass"] = (result["pooled"]["high"] + result["pooled"]["low"] >= 400
                               and min(result[k]["coverage"] for k in ("2013-2019", "2020-2023")) >= .9)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--verify", action="store_true", help="Verify the saved result against local inputs")
    args = parser.parse_args()
    require_review_complete(BASE, read_records(BASE / "cycles.jsonl"))
    input_path = OUT / "wti_exploratory_raw_inputs.json"
    result_path = OUT / "EXPLORATORY_RESULTS.json"
    if args.verify:
        raw = input_path.read_bytes()
        inputs = json.loads(raw)
    else:
        inputs = capture()
        raw = json.dumps(inputs, sort_keys=True).encode()
        input_path.write_bytes(raw)
    summary = {"input_sha256": hashlib.sha256(raw).hexdigest(),
               "lag14": evaluate(inputs, 14), "lag21": evaluate(inputs, 21)}
    if args.verify:
        if summary != json.loads(result_path.read_text(encoding="utf-8")):
            raise ValueError("Saved WTI exploratory result differs from replay")
        print("Verified WTI exploratory results against saved inputs")
    else:
        payload = json.dumps(summary, indent=2, allow_nan=False) + "\n"
        result_path.write_text(payload, encoding="utf-8")
        print(payload)
