"""Registered GLD half-hour forecasting comparison."""
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from .reality_check import stationary_indices

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "research/replication_first/gld_intraday_audit"


def evaluate():
    raw = (ROOT / "research/data/gld_intraday_endpoints_2016_2023.json").read_bytes()
    audit = json.loads((BASE / "completion.json").read_text())
    if hashlib.sha256(raw).hexdigest() != audit["sha256"]:
        raise ValueError("Unregistered GLD endpoint archive")
    rows = json.loads(raw)
    if len(rows) != 1994 or any(day not in ("2021","2022","2023","2016","2017","2018","2019","2020") for day in {d[:4] for d in rows}):
        raise ValueError("Unexpected dates")
    pairs = []
    start = 0
    for date, bars in sorted(rows.items()):
        times = [pd.Timestamp(b["t"]).tz_convert("America/New_York").strftime("%Y-%m-%d %H:%M:%S")
                 for b in bars]
        if times != [f"{date} {clock}:00" for clock in ("11:30", "11:59", "15:30", "15:59")]:
            raise ValueError(f"Wrong endpoints: {date}")
        p = np.array([bars[0]["o"], bars[1]["c"], bars[2]["o"], bars[3]["c"]])
        if not np.isfinite(p).all() or (p <= 0).any():
            raise ValueError(f"Invalid prices: {date}")
        pairs.append(np.log(p[1::2] / p[::2]))
        start += date < "2021-01-01"
    x, y = np.asarray(pairs).T
    if start != 1248:
        raise ValueError("Unexpected training count")
    errors = []
    slopes = []
    for i in range(start, len(y)):
        dx, dy = x[:i] - x[:i].mean(), y[:i] - y[:i].mean()
        slope = (dx @ dy) / (dx @ dx)
        baseline = y[:i].mean()
        forecast = baseline + slope * (x[i] - x[:i].mean())
        slopes.append(slope)
        errors.append([(y[i] - baseline)**2, (y[i] - forecast)**2])
    errors = np.asarray(errors)
    avg, model = errors.mean(axis=0)
    delta = errors[:, 0] - errors[:, 1]
    rng = np.random.default_rng(457)
    idx = stationary_indices(len(errors), 10000, 1 / 21, rng)
    interval = np.quantile(delta[idx].mean(axis=1), [.025, .975]).tolist()
    r2 = float(1 - model / avg)
    return {"train":start, "test":len(errors), "initial_slope":float(slopes[0]),
            "mean_mse":float(avg), "model_mse":float(model), "r2_oos":r2, "paired_interval":interval,
            "advance":bool(slopes[0]>0 and r2>=.0025 and interval[0]>0)}
