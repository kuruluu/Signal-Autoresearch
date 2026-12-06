"""Score the preregistered EUR/USD post-London quote comparison."""
import json
import math
import argparse
from collections import Counter, defaultdict

import numpy as np

from researchlab.fx_fixing_capture import DIRECTORY, MONTHS, calendar


def account(rows, bps, years=4):
    equity = 10000.0
    curve, returns = [equity], []
    for entry, exit in rows:
        ask = entry[2] * (1 + bps / 10000)
        bid = exit[1] * (1 - bps / 10000)
        units = math.floor((min(10000, equity) - 2) / ask)
        previous = equity
        if units > 0:
            equity += units * (bid - ask) - 4
        returns.append(math.log(equity / previous))
        curve.append(equity)
    marks = np.asarray(curve)
    return np.asarray(returns), dict(
        terminal_usd=equity,
        cagr=(equity / 10000) ** (1 / years) - 1,
        closed_drawdown=float(np.max(1 - marks / np.maximum.accumulate(marks))),
    )


def load(months=MONTHS):
    quotes, coverage = [], Counter()
    for month in months:
        path = DIRECTORY / "fx_raw_monthly" / f"{month}.json"
        records = json.loads(path.read_text())["records"]
        windows = calendar(month)
        if records.keys() != windows.keys():
            raise ValueError(f"Inconsistent calendar: {month}")
        for day, rows in sorted(records.items()):
            coverage[day[:4], "expected"] += 1
            if len(rows) != 4:
                raise ValueError(f"Invalid row count: {day}")
            for quote, (start, end) in zip(rows, windows[day]):
                if quote and not (start <= quote[0] < end and 0 < quote[1] <= quote[2]):
                    raise ValueError(f"Invalid quote: {day}")
            if all(rows):
                coverage[day[:4], "paired"] += 1
                quotes.append((day, rows))
    audit = {year: {k:coverage[year,k] for k in ("expected","paired")}
             for year in sorted({month[:4] for month in months})}
    return quotes, audit


def score(quotes, audit, months=MONTHS):
    if (any(row["paired"] < 200 for row in audit.values())
            or len(quotes) / sum(row["expected"] for row in audit.values()) < 0.85):
        raise ValueError(f"Insufficient quote coverage: {audit}")
    midpoint = np.array([[0.5 * (q[1] + q[2]) for q in rows] for _, rows in quotes])
    control_gross = np.log(midpoint[:,1] / midpoint[:,0])
    candidate_gross = np.log(midpoint[:,3] / midpoint[:,2])
    origin_month = defaultdict(list)
    for i, (day, _) in enumerate(quotes):
        origin_month[day[:6]].append(i)
    n = len(months)
    starts = np.random.default_rng(564).integers(n, size=(5000,(n+2)//3))
    indices = ((starts[..., None] + np.arange(3)) % n).reshape(5000,-1)[:,:n]
    counts = np.asarray([len(origin_month[m]) for m in months])

    def interval(returns):
        month_sums = np.asarray([returns[origin_month[m]].sum() for m in months])
        draws = month_sums[indices].sum(axis=1) / counts[indices].sum(axis=1)
        return np.quantile(draws * 10000,[0.025,0.975]).tolist()

    result = dict(coverage=audit, midpoint_candidate_bp=float(candidate_gross.mean()*10000),
                  midpoint_excess_bp=float((candidate_gross-control_gross).mean()*10000))
    for label, bps in (("base",0.5),("stress",2.0)):
        c, candidate = account(((r[2],r[3]) for _,r in quotes), bps, len(audit))
        b, control = account(((r[0],r[1]) for _,r in quotes), bps, len(audit))
        result[label] = dict(candidate=candidate, control=control,
                             candidate_daily_bp=float(c.mean()*10000),
                             paired_daily_bp=float((c-b).mean()*10000),
                             candidate_interval_bp=interval(c), paired_interval_bp=interval(c-b))
    stress=result["stress"]
    result["advance"]=(stress["candidate_interval_bp"][0]>0
                       and stress["paired_interval_bp"][0]>0 and stress["candidate"]["cagr"]>0)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--amended", action="store_true")
    args = parser.parse_args()
    months = MONTHS[:36] if args.amended else MONTHS
    result=json.dumps(score(*load(months), months=months),indent=2)+"\n"
    output = DIRECTORY / "amended" if args.amended else DIRECTORY
    output.mkdir(exist_ok=True)
    (output/"RESULTS.json").write_text(result,encoding="utf-8")
    print(result,end="")
