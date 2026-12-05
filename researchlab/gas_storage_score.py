"""Score registered UNG volatility and execution timing comparisons."""
import json
from math import floor

import numpy as np
import pandas as pd

from researchlab.allocation_quotes import select_quote
from researchlab.gas_storage_calendar import DIRECTORY
from researchlab.gas_storage_capture import WINDOWS, quote_window


def midpoint(quote):
    return (quote["bp"] + quote["ap"]) / 2


def verify_saved_quotes(quotes):
    for (date, window), quote in quotes.items():
        if quote is None:
            continue
        start, end = quote_window(date, window)
        if (select_quote([quote], start, end) is None
                or (window == "decision" and pd.Timestamp(quote["t"]) >= end)):
            raise ValueError(f"Ineligible quote at {date} {window}")


def shortfall(quote, decision, final, side, slippage):
    target = floor(10000 / decision)
    if target < 1:
        raise ValueError("Order budget cannot buy one share")
    price_key, size_key = ("ap", "as") if side == 1 else ("bp", "bs")
    price = quote[price_key] * (1 + side * slippage / 10000)
    affordable = floor(10000 / price) if side == 1 else target
    filled = min(target, affordable, quote[size_key] * 100)
    realized = filled * (price - decision)
    opportunity = (target - filled) * (final - decision)
    return side * (realized + opportunity) / (target * decision) * 10000, filled / target


def score(weeks, quotes):
    count = len(weeks)
    volatility = np.full((count, 2), np.nan)
    execution = np.full((count, 2, 2, 2, 2), np.nan)
    missing = []
    for i, week in enumerate(weeks):
        if week["exclusion"]:
            continue
        wed, thu = [
            {key: quotes[week[day], key] for key in WINDOWS}
            for day in ("wednesday", "thursday")
        ]
        if any(value is None for value in (*wed.values(), *thu.values())):
            missing.append(week["thursday"])
            continue
        for j, window in enumerate(("five", "delayed")):
            volatility[i, j] = 10000 * (
                abs(np.log(midpoint(thu[window]) / midpoint(thu["decision"])))
                - abs(np.log(midpoint(wed[window]) / midpoint(wed["decision"])))
            )
        for b, slippage in enumerate((2, 10)):
            for s, side in enumerate((1, -1)):
                for t, window in enumerate(("immediate", "delayed")):
                    execution[i, b, s, t] = shortfall(
                        thu[window], midpoint(thu["decision"]), midpoint(thu["delayed"]),
                        side, slippage,
                    )
    pairs = int(np.isfinite(volatility[:, 0]).sum())
    if pairs < 80:
        raise ValueError(f"Only {pairs} complete pairs")
    starts = np.random.default_rng(501).integers(count, size=(5000, (count+5)//6))
    indices = ((starts[..., None] + np.arange(6)) % count).reshape(5000, -1)[:, :count]

    def interval(values):
        return np.quantile(np.nanmean(values[indices], axis=1), [0.025, 0.975]).tolist()

    result = dict(pairs=pairs, missing=missing, mechanism={}, execution={})
    for j, label in enumerate(("five_minute", "thirty_minute")):
        values = volatility[:, j]
        result["mechanism"][label] = dict(mean_bp=float(np.nanmean(values)), interval_bp=interval(values))
    for b, label in enumerate(("base", "stress")):
        metrics = {}
        for s, side in enumerate(("buy", "sell")):
            sample = execution[:, b, s]
            costs = sample[..., 0]
            metrics[side] = dict(
                mean_bp=np.nanmean(costs, axis=0).tolist(),
                p90_bp=np.nanquantile(costs, 0.90, axis=0).tolist(),
                mean_fill=np.nanmean(sample[..., 1], axis=0).tolist(),
                delay_delta_interval_bp=interval(costs[:, 1] - costs[:, 0]),
            )
        metrics["pooled_mean_bp"] = np.nanmean(execution[:, b, :, :, 0], axis=(0, 1)).tolist()
        result["execution"][label] = metrics
    stress = result["execution"]["stress"]
    result["advance"] = all(
        metrics["delay_delta_interval_bp"][1] < 0
        and metrics["p90_bp"][1] <= metrics["p90_bp"][0]
        and metrics["mean_fill"][1] >= metrics["mean_fill"][0]
        for metrics in (stress["buy"], stress["sell"])
    )
    return result


if __name__ == "__main__":
    weeks = json.loads((DIRECTORY / "eligible_weeks.json").read_text())
    rows = [json.loads(line) for line in (DIRECTORY / "ung_raw_quotes.jsonl").read_text().splitlines()]
    quotes = {(r["date"], r["window"]): r["quote"] for r in rows}
    expected = {(w[day], window) for w in weeks if not w["exclusion"]
                for day in ("wednesday", "thursday") for window in WINDOWS}
    if quotes.keys() != expected or len(rows) != len(quotes):
        raise ValueError("Capture incomplete or contains duplicate entries")
    verify_saved_quotes(quotes)
    result = json.dumps(score(weeks, quotes), indent=2) + "\n"
    (DIRECTORY / "RESULTS.json").write_text(result, encoding="utf-8")
    print(result, end="")
