"""Build the registered insider pairs using pre-entry covariates only."""
import json
from bisect import bisect_left
from collections import Counter, defaultdict
from datetime import date

import numpy as np

from researchlab.inside_routine_market import DIRECTORY, frozen


def cash_dates(rows):
    ids = set()
    cash = defaultdict(float)
    for action in rows:
        if action["kind"] == "cash_dividends":
            identifier, day, amount = action["id"], action["ex_date"], float(action["rate"])
            if identifier in ids or amount <= 0:
                raise ValueError("Duplicate or invalid distribution")
            ids.add(identifier)
            cash[day] += amount
    return cash


def match(data, sample):
    sessions, events = sample["sessions"], sample["events"]
    bars, actions = data["bars"], data["actions"]
    cohorts = Counter(row["routine"] for row in events)
    excluded = Counter()
    quarters = defaultdict(list)
    cash = {ticker: cash_dates(rows) for ticker, rows in actions.items()}
    for row in events:
        ticker = row["ticker"]
        entry, exit = (bisect_left(sessions, row[key]) for key in ("entry", "exit"))
        window = sessions[entry-21:exit+1]
        if any(day not in bars[ticker] or day not in bars["SPY"] for day in window):
            excluded[row["routine"]] += 1
            continue
        relevant = [action for symbol in (ticker,"SPY") for action in actions.get(symbol, [])
                    if action["kind"] != "cash_dividends"
                    and window[0] <= (action.get("effective_date") or action["process_date"]) <= window[-1]]
        if relevant:
            excluded[row["routine"]] += 1
            continue
        history = sessions[entry-21:entry]
        _, close, volume = np.asarray([bars[ticker][day] for day in history]).T
        payout = cash.get(ticker, {})
        daily = np.log((close[1:] + [payout.get(day,0) for day in history[1:]]) / close[:-1])
        vector = [daily.sum(), daily.std(ddof=1), np.log(np.median(close * volume))]
        if not np.isfinite(vector).all():
            excluded[row["routine"]] += 1
            continue
        day = date.fromisoformat(row["entry"])
        quarters[day.year, (day.month-1)//3].append((row, vector))
    if any(excluded[k] / cohorts[k] > 0.1 for k in cohorts):
        raise ValueError("Exceeds registered market coverage losses")
    pairs, balance = [], []
    for group in quarters.values():
        raw = np.array([features for _, features in group])
        scale = raw.std(axis=0, ddof=1) if len(raw) > 1 else np.ones(3)
        scale[scale == 0] = 1
        z = (raw - raw.mean(axis=0)) / scale
        available = {i for i,(row,_) in enumerate(group) if row["routine"]}
        for i, (event, _) in enumerate(group):
            if event["routine"]:
                continue
            filing = date.fromisoformat(event["filing"])
            eligible = [j for j in available
                        if abs((date.fromisoformat(group[j][0]["filing"])-filing).days) <= 45
                        and np.max(np.abs(z[i]-z[j])) <= 1]
            if not eligible:
                continue
            j = min(eligible,key=lambda k:(np.linalg.norm(z[i]-z[k]),
                                         group[k][0]["filing"],group[k][0]["ticker"]))
            available.remove(j)
            pairs.append([event, group[j][0]])
            balance.append((z[i]-z[j]).tolist())
    coverage = dict(pairs=len(pairs), unique_issuers=[len({p[i]["cik"] for p in pairs}) for i in (0,1)],
                    rejected_by_routine_flag=dict(excluded))
    if balance:
        coverage["mean_paired_standardized_difference"] = np.mean(balance,axis=0).tolist()
    coverage["passed"] = len(pairs) >= 40 and min(coverage["unique_issuers"]) >= 15
    return pairs, coverage


if __name__ == "__main__":
    data = json.loads((DIRECTORY/"insider_raw_market.json").read_text())
    pairs, audit = match(data, frozen())
    (DIRECTORY/"insider_raw_pairs.json").write_text(json.dumps(pairs),encoding="utf-8")
    (DIRECTORY/"MATCH_AUDIT.txt").write_text(json.dumps(audit,indent=2)+"\n",encoding="utf-8")
    print(audit)
