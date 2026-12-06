"""Validate and score the registered DivSeason portfolio vintage."""
import csv
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
from urllib.request import urlopen

import numpy as np
import pandas as pd

from researchlab.research_review import read_records, require_review_complete

BASE = Path("research/replication_first")
OUT = BASE/"dividend_month_audit"
URL = ("https://drive.usercontent.google.com/download"
       "?id=1JvBy6oELvd6lR-GsUyAyI6NhUxTLVNAB&export=download")
RECOVERED_URL = URL.replace("1JvBy6oELvd6lR-GsUyAyI6NhUxTLVNAB",
                            "1mqiar5h1Snj-6aKf5T0K9NNQ-6qXugje")
FIELDS = ["signalname", "port", "date", "ret", "signallag", "Nlong", "Nshort"]
LAST_DAY = date(2023, 12, 31)


def capture(url=URL):
    digest = sha256()
    selected = []
    with urlopen(url, timeout=40) as response:
        if "PredictorPortsFull.csv" not in response.headers.get("Content-Disposition", ""):
            raise ValueError("Unexpected archive attachment")

        def lines():
            for line in response:
                digest.update(line)
                yield line.decode("utf-8-sig")

        reader = csv.DictReader(lines())
        if reader.fieldnames != FIELDS:
            raise ValueError("Unexpected archive schema")
        for row in reader:
            if date.fromisoformat(row["date"]) > LAST_DAY:
                raise ValueError("Archive date exceeds the registered boundary")
            if row["signalname"] == "DivSeason":
                selected.append(row)
    return pd.DataFrame(selected, columns=FIELDS), digest.hexdigest()


def validate(frame):
    frame = frame.copy()
    frame["month"] = pd.PeriodIndex(frame.date, freq="M")
    if set(frame.port) != {"01", "02", "LS"} or frame.duplicated(["month", "port"]).any():
        raise ValueError("Unexpected portfolio labels or duplicate months")
    for column in ("ret", "Nlong", "Nshort"):
        frame[column] = pd.to_numeric(frame[column], errors="raise")
    returns = frame.pivot(index="month", columns="port", values="ret")
    matched = returns.dropna()
    if matched.empty or returns.LS.notna().sum() != len(matched):
        raise ValueError("Missing leg for archived spread")
    error = (matched.LS - (matched["02"]-matched["01"])).abs().max()
    if error > 1e-8:
        raise ValueError("Archived spread does not match its legs")
    return returns, float(error)


def window(returns, counts, start, end):
    index = pd.period_range(start, end, freq="M")
    rows = returns.reindex(index).dropna()
    values = rows.LS.reindex(index).to_numpy()
    rng = np.random.default_rng(666)
    starts = rng.integers(len(index), size=(20000, (len(index)+5)//6))
    blocks = ((starts[..., None]+np.arange(6)) % len(index)).reshape(20000, -1)
    samples = values[blocks[:, :len(index)]]
    sizes = np.isfinite(samples).sum(axis=1)
    means = np.nansum(samples[sizes > 0], axis=1)/sizes[sizes > 0]
    return dict(n=len(rows), first=str(rows.index.min()), last=str(rows.index.max()),
                mean_pct=rows.LS.mean(), conventional_t=rows.LS.mean()/rows.LS.sem(),
                ci95_pct=np.quantile(means, [.025, .975]).tolist(),
                long_pct=rows["02"].mean(), off_cycle_pct=rows["01"].mean(),
                median_stock_counts=counts.reindex(rows.index).median().to_dict())


def results(frame, digest, returns, error):
    counts = frame.assign(month=pd.PeriodIndex(frame.date, freq="M"),
                          Nlong=pd.to_numeric(frame.Nlong)).pivot(
                              index="month", columns="port", values="Nlong")[["02", "01"]]
    historical = window(returns, counts, "1927-01", "2011-12")
    pooled = window(returns, counts, "2012-01", "2023-12")
    early = window(returns, counts, "2012-01", "2017-12")
    late = window(returns, counts, "2018-01", "2023-12")
    return dict(archive_sha256=digest, max_spread_error_pct=error, rows=len(frame),
                  h01=historical, m01=dict(pooled=pooled, early=early, late=late,
                  advance=pooled["n"] >= 120 and pooled["ci95_pct"][0] > 0
                  and all(s["n"] >= 60 and s["mean_pct"] > 0 for s in (early, late))))


def retest():
    original = json.loads((OUT/"RESULTS.json").read_text())
    with ThreadPoolExecutor(max_workers=2) as pool:
        (old_frame, old_digest), (new_frame, new_digest) = pool.map(capture, (URL, RECOVERED_URL))
    if old_digest != original["archive_sha256"]:
        raise ValueError("Original archive digest mismatch")
    old, _ = validate(old_frame)
    new, error = validate(new_frame)
    expected = pd.period_range("2023-01", "2023-12", freq="M")
    if not old.index.isin(new.index).all() or not new.index.difference(old.index).equals(expected):
        raise ValueError("Archive lacks exact registered coverage extension")
    overlap = new.loc[old.index, old.columns]
    if not np.allclose(old, overlap, atol=1e-8, rtol=0, equal_nan=True):
        raise ValueError("Archived portfolio returns differ over overlap")
    if new.loc[expected].isna().any().any():
        raise ValueError("Recovered archive has missing portfolio values")
    result = results(new_frame, new_digest, new, error)
    result.update(original_archive_sha256=old_digest, overlap_months=len(old),
                  overlap_max_error_pct=float((old-overlap).abs().max().max()),
                  recovered_months=len(expected))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--retest", action="store_true")
    args = parser.parse_args()
    require_review_complete(BASE, read_records(BASE/"cycles.jsonl"))
    if args.retest:
        target = OUT/"RECOVERY_RESULTS.json"
        result = retest()
    else:
        target = OUT/"RESULTS.json"
        frame, digest = capture()
        returns, error = validate(frame)
        result = results(frame, digest, returns, error)
    target.write_text(json.dumps(result, indent=2, allow_nan=False)+"\n")


if __name__ == "__main__":
    main()
