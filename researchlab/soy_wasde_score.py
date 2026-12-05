"""Score preregistered soybean release and revision diagnostics."""
import json
from pathlib import Path

import numpy as np
import pandas as pd

from researchlab.soy_wasde_quotes import DIRECTORY, WINDOWS, calendar, read_quotes, tasks_for


def log_marks(quotes, date):
    if not date:
        return None
    rows = [quotes.get((date, window)) for window in WINDOWS]
    if not all(rows):
        return None
    return np.log([(r["bp"] + r["ap"]) / 2 for r in rows])


def score(pairs, quotes):
    months = pd.period_range("2018-01", "2023-12", freq="M")
    n = len(months)
    values = np.full((n, 3), np.nan)
    low = np.zeros(n, dtype=bool)
    signs = np.zeros(n, dtype=int)
    no_quotes = []
    for pair in pairs:
        i = months.get_loc(pd.Period(pair["release"], freq="M"))
        event = log_marks(quotes, pair["release"])
        control = log_marks(quotes, pair["control"])
        if event is None or control is None:
            no_quotes.append(pair["release"])
            continue
        low[i] = pair["low"]
        signs[i] = -pair["revision_direction"]
        values[i, :2] = 10000 * (abs(event[1:] - event[0]) - abs(control[1:] - control[0]))
        if signs[i]:
            values[i, 2] = 10000 * signs[i] * ((event[2]-event[1]) - (control[2]-control[1]))
    matched = np.isfinite(values[:, 0])
    low_count, ordinary_count = int(np.sum(low & matched)), int(np.sum(~low & matched))
    if low_count + ordinary_count < 45 or min(low_count, ordinary_count) < 15:
        raise ValueError(f"Insufficient pair coverage: {low_count} low and {ordinary_count} ordinary")
    starts = np.random.default_rng(540).integers(n, size=(5000, (n+5)//6))
    sample = ((starts[..., None] + np.arange(6)) % n).reshape(5000, -1)[:, :n]

    def sampled_mean(x):
        draws = x[sample]
        count = np.isfinite(draws).sum(axis=1)
        return np.divide(np.nansum(draws, axis=1), count,
                         out=np.full(len(count), np.nan), where=count > 0)

    def summarize(x):
        draws = sampled_mean(x)
        return dict(mean_bp=float(np.nanmean(x)),
                    interval_bp=np.quantile(draws[np.isfinite(draws)], [0.025, 0.975]).tolist())

    first = values[:, 0]
    release_effect = summarize(first)
    low_values, ordinary_values = np.where(low, first, np.nan), np.where(~low, first, np.nan)
    delta = sampled_mean(low_values) - sampled_mean(ordinary_values)
    regime = dict(mean_bp=float(np.nanmean(low_values) - np.nanmean(ordinary_values)),
                  interval_bp=np.quantile(delta[np.isfinite(delta)], [0.025, 0.975]).tolist())
    direction = summarize(values[:, 2])
    directions = {label: dict(count=int(np.sum(signs == sign)),
                             mean_bp=float(np.nanmean(values[signs == sign, 2])))
                  for label, sign in (("stocks_down", 1), ("stocks_up", -1))}
    return dict(
        low_count=low_count, ordinary_count=ordinary_count, missing_pairs=no_quotes,
        first_five_minutes=release_effect, thirty_minutes=summarize(values[:, 1]),
        low_vs_ordinary=regime,
        regime_means_bp=dict(low=float(np.nanmean(low_values)), ordinary=float(np.nanmean(ordinary_values))),
        directional=direction, directional_groups=directions,
        mechanism_advance=release_effect["interval_bp"][0] > 0 and regime["interval_bp"][0] > 0,
        execution_advance=direction["interval_bp"][0] > 0
        and all(row["mean_bp"] > 0 for row in directions.values()),
    )


if __name__ == "__main__":
    pairs = calendar()
    keys = tasks_for(pairs)
    quotes = read_quotes(Path(DIRECTORY / "soy_raw_quotes.jsonl"), keys)
    if quotes.keys() != set(keys):
        raise ValueError("Quote capture incomplete")
    result = json.dumps(score(pairs, quotes), indent=2) + "\n"
    (DIRECTORY / "RESULTS.json").write_text(result, encoding="utf-8")
    print(result, end="")
