"""Score the registered EUR/USD post-L mechanism and bid/ask diagnostic."""
from hashlib import sha256
import json

import numpy as np
import pandas as pd

from researchlab.fx_fixing_post_london_capture import BASE, OUT, YEARS, windows
from researchlab.research_review import read_records, require_review_complete


def returns(payload):
    rows = {}
    for month,data in payload.items():
        index = pd.period_range(month,month,freq="M")[0]
        expected = pd.bdate_range(index.start_time,index.end_time).strftime("%Y-%m-%d")
        if sorted(data["days"]) != list(expected):
            raise ValueError("Nominal weekdays differ from registered calendar")
        for day,marks in data["days"].items():
            allowed = windows(day)
            row = {}
            for label,(timestamp,bid,ask) in marks.items():
                lower, upper, _ = allowed[label]
                if not lower <= timestamp <= upper or not 0 < bid <= ask:
                    raise ValueError("Frozen quote violates registered endpoint")
            if {"mid_entry","mid_exit"} <= marks.keys():
                first = sum(marks["mid_entry"][1:])
                final = sum(marks["mid_exit"][1:])
                row["mid_bp"] = 10000*np.log(final/first)
            if {"buy","sell"} <= marks.keys():
                gross = marks["sell"][1]/marks["buy"][2]
                row["spread_bp"] = 10000*(gross-1)
                for bp in (1,2):
                    cost = bp/10000
                    row[f"stress_{bp}_bp"] = 10000*(gross*(1-cost)/(1+cost)-1)
            rows[day] = row
    return pd.DataFrame.from_dict(rows,orient="index").sort_index().reindex(sorted(rows))


def stats(parts):
    rng = np.random.default_rng(687)
    sums = np.zeros(20000)
    counts = np.zeros(20000,dtype=int)
    for values in parts:
        n = len(values)
        start = rng.integers(n,size=(20000,(n+9)//10))
        index = ((start[...,None]+np.arange(10)) % n).reshape(20000,-1)[:,:n]
        draws = values[index]
        sums += np.nansum(draws,axis=1)
        counts += np.isfinite(draws).sum(axis=1)
    pooled = np.concatenate(parts)
    usable = np.isfinite(pooled)
    if not usable.any():
        return dict(n=0,nominal=len(pooled),coverage=0.,mean_bp=None,ci95_bp=None)
    means = sums[counts>0]/counts[counts>0]
    return dict(n=int(usable.sum()),nominal=len(pooled),coverage=float(usable.mean()),
                mean_bp=float(np.nanmean(pooled)),ci95_bp=np.quantile(means,[.025,.975]).tolist())


def main():
    require_review_complete(BASE, read_records(BASE/"cycles.jsonl"))
    raw = (OUT/"endpoint_raw_inputs.json").read_bytes()
    quality = json.loads((OUT/"INPUT_QUALITY.json").read_text())
    if sha256(raw).hexdigest() != quality["input_sha256"]:
        raise ValueError("Frozen endpoint input digest mismatch")
    payload = json.loads(raw)
    if set(payload) != {f"{y}-{m:02}" for y in YEARS for m in range(1,13)}:
        raise ValueError("Wrong registered set of source months")
    frame = returns(payload)
    by_year = {str(year):frame.loc[f"{year}-01-01":f"{year}-12-31"] for year in YEARS}
    yearly = {y:{k:stats([part[k].to_numpy()]) for k in frame} for y,part in by_year.items()}
    pooled = {k:stats([by_year[y][k].to_numpy() for y in ("2022","2023")]) for k in frame}
    covered = all(yearly[y][key]["coverage"]>=.8 for y in ("2022","2023")
                  for key in ("mid_bp","spread_bp"))
    h = yearly["2019"]["mid_bp"]
    output = dict(input_sha256=quality["input_sha256"],yearly=yearly,m01_pooled=pooled,
                  historical_direction=h["coverage"]>=.8 and h["ci95_bp"][0]>0,
                  modern_coverage_pass=covered,advance=covered
                  and all(pooled[k]["ci95_bp"][0]>0 for k in ("mid_bp","stress_2_bp"))
                  and all(yearly[y]["stress_2_bp"]["mean_bp"]>0 for y in ("2022","2023")))
    (OUT/"RESULTS.json").write_text(json.dumps(output,indent=2,allow_nan=False)+"\n")


if __name__ == "__main__":
    main()
