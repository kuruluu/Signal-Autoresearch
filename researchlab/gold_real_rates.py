"""Registered GLD association with daily Treasury rate changes."""
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "research/replication_first/gold_real_rates_audit"
INPUTS = {
    ROOT / "research/data/GLD.csv": (
        "8f9f02839a3a327530c176e31a787ead97bb132093540e5adcb342eba4b0ed7f", "close"),
    BASE / "DFII10.csv": (
        "7a25057c37d0a30b04246d50c1e4c14e3122eb5d456800e727a82c4432fbb4fe", "DFII10"),
    BASE / "T10YIE.csv": (
        "750bef05fc0715b54d52bad870247f51d8e5ddc5f5acf71a86810bde60b7a50f", "T10YIE"),
}


def read(path, digest, column):
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError(f"Unregistered input: {path.name}")
    value = pd.read_csv(path, index_col=0, parse_dates=True, na_values=".")[column].dropna()
    if not value.index.is_unique or not value.index.is_monotonic_increasing:
        raise ValueError(f"Invalid dates: {path.name}")
    if value.index.max() > pd.Timestamp("2023-12-29") or not np.isfinite(value).all():
        raise ValueError(f"Invalid input: {path.name}")
    return value


def fit(frame):
    target = frame.close.to_numpy()
    design = np.column_stack([np.ones(len(frame)), frame[["DFII10", "T10YIE"]]])
    beta, _, rank, _ = np.linalg.lstsq(design, target, rcond=None)
    if rank != design.shape[1]:
        raise ValueError("Regression design is rank deficient")
    residual = target - design @ beta
    scores = design * residual[:, None]
    meat = scores.T @ scores
    for lag in range(1, 6):
        cross = scores[lag:].T @ scores[:-lag]
        meat += (1 - lag / 6) * (cross + cross.T)
    bread = np.linalg.inv(design.T @ design)
    se = np.sqrt(np.diag(bread @ meat @ bread))
    return {
        "rows": len(frame),
        "coefficients": dict(zip(("intercept", "real_yield", "breakeven"), beta.tolist())),
        "hac95_real_yield": [float(beta[1] - 1.96 * se[1]), float(beta[1] + 1.96 * se[1])],
        "r_squared": float(1 - residual @ residual / np.square(target - target.mean()).sum()),
    }


def evaluate():
    data = pd.concat([read(path, *spec) for path, spec in INPUTS.items()], axis=1, join="inner")
    if len(data) != 4246 or (data.close <= 0).any():
        raise ValueError("Unexpected matched prices")
    data["close"] = np.log(data.close)
    changes = data.diff().iloc[1:]
    history = fit(changes.loc[:"2021-02-12"])
    later = fit(changes.loc["2021-02-16":"2023-12-29"])
    return {"historical": history, "later": later,
            "historical_association_supported": history["hac95_real_yield"][1] < 0}


if __name__ == "__main__":
    print(json.dumps(evaluate(), indent=2))
