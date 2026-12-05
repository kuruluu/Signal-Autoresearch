"""Replay the separately registered calendar-matched Treasury diagnostic."""
import json

import numpy as np
import pandas as pd

from researchlab.treasury_month_end import DIRECTORY, excess, load


def score(curve, repo, excluded):
    calendar = curve.index.to_period("M")
    months = pd.period_range("1998-03", "2017-12", freq="M")
    frame = pd.DataFrame(index=months, columns=["late", "control"], dtype=float)
    unmatched = 0
    for month in months:
        if str(month) in excluded:
            continue
        dates = curve.index[calendar == month]
        late = dates[-4:]
        span = late[-1] - late[0]
        candidates = [i for i in range(3, len(dates) - 3) if dates[i] - dates[i-3] == span]
        if not candidates:
            unmatched += 1
            continue
        i = min(candidates, key=lambda i: (abs(i - (len(dates) - 1) / 2), i))
        frame.loc[month] = [
            excess(curve, repo, late),
            excess(curve, repo, dates[i-3:i+1]),
        ]
    frame *= 10000
    diff = frame["late"] - frame["control"]
    n = len(frame)
    starts = np.random.default_rng(496).integers(n, size=(5000, (n+5)//6))
    indices = ((starts[..., None] + np.arange(6)) % n).reshape(5000, -1)[:, :n]
    interval = np.quantile(np.nanmean(diff.to_numpy()[indices], axis=1), [0.025, 0.975])
    return {
        "months": int(diff.count()), "unmatched": unmatched,
        "mean_bp": {**frame.mean().to_dict(), "difference": float(diff.mean())},
        "paired_interval_bp": interval.tolist(),
        "subperiod_difference_bp": {
            "1998-2007": float(diff.loc[:"2007-12"].mean()),
            "2008-2017": float(diff.loc["2008-01":].mean()),
        },
        "advance": bool(interval[0] > 0),
    }


if __name__ == "__main__":
    original = json.loads((DIRECTORY / "RESULTS.json").read_text())
    result = score(*load(), excluded=set(original["excluded_months"]))
    print(json.dumps(result, indent=2))
