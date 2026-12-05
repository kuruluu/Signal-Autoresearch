"""Registered USO release-day intraday forecast diagnostic."""
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from .reality_check import stationary_indices

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "research/replication_first/oil_eia_audit"


def evaluate():
    source = ROOT / "research/data/uso_eia_endpoints_reconciled_2016_2023.json"
    audit = json.loads((BASE / "quality_summary_retry.json").read_text())
    raw = source.read_bytes()
    if hashlib.sha256(raw).hexdigest() != audit["reconciled_sha256"]:
        raise ValueError("Unexpected USO endpoint digest")
    rows = json.loads(raw)
    release = json.loads((BASE / "release_dates.json").read_text())
    expected = {day for day in release if pd.Timestamp(day).weekday() == 2}
    if len(rows) != 350 or expected - rows.keys() != set(audit["remaining"]) or rows.keys() - expected:
        raise ValueError("Unexpected release-date match")
    values = []
    for day, bars in sorted(rows.items()):
        times = [pd.Timestamp(row["t"]).tz_convert("America/New_York").strftime("%Y-%m-%d %H:%M:%S")
                 for row in bars]
        if times != [f"{day} {t}:00" for t in ("10:30", "10:59", "15:30", "15:59")]:
            raise ValueError(f"Wrong endpoints: {day}")
        price = np.array([bars[0]["o"], bars[1]["c"], bars[2]["o"], bars[3]["c"]])
        if not np.isfinite(price).all() or (price <= 0).any():
            raise ValueError(f"Invalid endpoint prices: {day}")
        values.append([day, np.log(price[1] / price[0]), np.log(price[3] / price[2])])
    frame = pd.DataFrame(values, columns=["date", "x", "y"])
    start = int(frame.date.searchsorted("2020-01-01"))
    design = np.column_stack([np.ones(len(frame)), frame.x])
    target = frame.y.to_numpy()
    errors = []
    slopes = []
    for i in range(start, len(frame)):
        y = target[:i]
        coef = np.linalg.lstsq(design[:i], y, rcond=None)[0]
        slopes.append(coef[1])
        errors.append([(target[i]-y.mean())**2, (target[i]-design[i]@coef)**2])
    errors = np.asarray(errors)
    baseline, model = errors.mean(axis=0)
    improvement = errors[:,0]-errors[:,1]
    idx = stationary_indices(len(errors),10000,1/8,np.random.default_rng(452))
    lo, hi = np.quantile(improvement[idx].mean(axis=1),[.025,.975]).tolist()
    r2 = float(1-model/baseline)
    initial = float(slopes[0])
    return {"train":start,"test":len(errors),"initial_slope":initial,"mean_mse":float(baseline),
            "model_mse":float(model),"r2_oos":r2,"paired_interval":[lo,hi],
            "advance":r2>=.005 and lo>0 and initial>0}
