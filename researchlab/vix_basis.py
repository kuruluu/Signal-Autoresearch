"""Historical VIX basis regressions for the registered Table 3 contrast."""
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from .reality_check import stationary_indices

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "research/replication_first/vix_basis_audit"
SPOT = ROOT / "research/replication_first/p45_audit/VIX_2004_2011.json"
DIGEST = "f93081f592644f193adafb08aba5fa4a5cfc60da9dfb235d5f0f1b5ab9fc8c11"
CODES = "FGHJKMNQUVXZ"


def verify(path, digest):
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError(f"Unexpected input fingerprint: {path.name}")


def normalize(level, date):
    return level / 10 if date < pd.Timestamp("2007-03-26") else level


def monthly_panel(normalized=False):
    verify(SPOT, DIGEST)
    spot = pd.read_json(SPOT, convert_dates=["date"]).set_index("date").close
    if not spot.index.is_unique or not spot.index.is_monotonic_increasing:
        raise ValueError("Invalid spot date index")
    spot = spot.loc["2006-01-01":"2011-12-31"]
    ends = spot.groupby(spot.index.to_period("M")).tail(1)
    if not ends.index.to_period("M").equals(pd.period_range("2006-01", "2011-12", freq="M")):
        raise ValueError("Missing spot months")
    manifest = json.loads((BASE / "quality_summary.json").read_text())
    values = []
    for i, day in enumerate(ends.index[:-1]):
        month = day.to_period("M") + 1
        code = f"{CODES[month.month - 1]}{month.year % 100:02}"
        path = ROOT / "research/data/vix_basis_contracts" / f"{code}.csv"
        meta = manifest[code]
        verify(path, meta["sha256"])
        contract = pd.read_csv(path)
        dates = pd.to_datetime(contract["Trade Date"], format="%m/%d/%Y")
        if (not dates.is_unique or not dates.is_monotonic_increasing
                or not contract.Futures.str.startswith(f"{code[0]} (").all()
                or dates.iloc[-1].to_period("M") != month
                or dates.iloc[-1].date().isoformat() != meta["last"]):
            raise ValueError(f"Invalid contract calendar: {code}")
        settle = pd.Series(contract.Settle.to_numpy(), index=dates)
        entry, final = settle.at[day], settle.iloc[-1]
        if normalized:
            entry, final = normalize(entry, day), normalize(final, dates.iloc[-1])
        levels = np.array([entry, final, ends.iloc[i], ends.iloc[i + 1]])
        if not np.isfinite(levels).all() or (levels <= 0).any():
            raise ValueError(f"Invalid level: {code}")
        values.append([entry - levels[2], levels[3] - levels[2], final - entry])
    return np.asarray(values)


def slopes(panel):
    centered = panel - panel.mean(axis=-2, keepdims=True)
    x = centered[..., :, 0]
    xy = (x[..., None] * centered[..., :, 1:]).sum(axis=-2)
    return xy / (x ** 2).sum(axis=-1)[..., None]


def evaluate(normalized=False):
    data = monthly_panel(normalized)
    if len(data) != 71:
        raise ValueError("Unexpected number of pairs")
    observed = slopes(data)
    sample = stationary_indices(71, 10000, 1 / 6, np.random.default_rng(405))
    draws = slopes(data[sample])
    limits = np.quantile(np.column_stack([draws, draws[:, 1] - draws[:, 0]]), [.025, .975], axis=0)
    passes = np.all(np.abs(observed - [.231, -.791]) <= .20) and limits[1, 2] < 0
    return {
        "months": len(data), "spot_slope": float(observed[0]), "futures_slope": float(observed[1]),
        "intervals": dict(zip(("spot", "futures", "futures_minus_spot"), limits.T.tolist())),
        "partial_replication_pass": bool(passes),
    }


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--normalize", action="store_true")
    print(json.dumps(evaluate(parser.parse_args().normalize), indent=2))
