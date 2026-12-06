"""Score the registered fixed-vintage FINRA short-volume diagnostic."""
import hashlib
import json

import numpy as np

from researchlab.finra_short_volume_capture import BASE, BOUNDARY, OUT, ROSTER
from researchlab.research_review import read_records, require_review_complete


def frozen(name, digest):
    data = (OUT/name).read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"Frozen input changed: {name}")
    return json.loads(data)


def formation_rows(volume, opens, events):
    dates = sorted(volume)
    event_factors = {
        s: (event["day"], 1 + event["ratio"]*event["child_open"]/event["parent_open"])
        for s, event in events.items()
    }
    rows = {}
    exclusion = {}
    for i in range(4, len(dates)-22):
        date = dates[i]
        window = dates[i-4:i+1]
        entry, leave = dates[i+2], dates[i+22]
        rows[date] = [np.nan]*2
        if entry < BOUNDARY <= leave:
            exclusion[date] = "UTX reorganization"
            continue
        available = set(ROSTER).intersection(*(volume[d].get("rows", {}) for d in window))
        if window[0] < BOUNDARY <= date:
            available.discard("UTX")
        if len(available) < 27:
            exclusion[date] = "Signal coverage"
            continue
        scores = {}
        returns = {}
        for s in sorted(available):
            numerator, denominator = map(sum, zip(*(volume[d]["rows"][s] for d in window)))
            scores[s] = numerator/denominator
            if entry not in opens[s] or leave not in opens[s]:
                break
            ret = opens[s][leave]/opens[s][entry]
            if s in event_factors:
                event_day, factor = event_factors[s]
                if entry < event_day <= leave:
                    ret *= factor
            returns[s] = ret-1
        if len(returns) != len(available):
            exclusion[date] = "Price coverage"
            continue
        ranking = sorted(available, key=lambda s: (scores[s], s))
        low = np.mean([returns[s] for s in ranking[:6]])
        high = np.mean([returns[s] for s in ranking[-6:]])
        universe = np.mean(list(returns.values()))
        rows[date] = [low-high, low-universe]
    return rows, exclusion


def aggregate(rows):
    sample = np.array(rows, dtype=float)
    n = len(sample)
    paired = int(np.isfinite(sample[:, 0]).sum())
    if not paired:
        raise ValueError("No eligible formation returns")
    rng = np.random.default_rng(613)
    estimates = []
    for _ in range(20):
        starts = rng.integers(n, size=(500, (n+39)//40))
        ix = ((starts[:, :, None]+np.arange(40))%n).reshape(500, -1)[:, :n]
        estimates.extend(np.nanmean(sample[ix], axis=1))
    mean = np.nanmean(sample, axis=0)
    lower, upper = np.quantile(estimates, [.025, .975], axis=0)
    return dict(nominal=n, paired=paired, coverage=paired/n,
                low_minus_high=float(mean[0]), low_minus_high_ci95=[float(lower[0]), float(upper[0])],
                low_minus_universe=float(mean[1]), low_minus_universe_ci95=[float(lower[1]), float(upper[1])])


def evaluate(volume, opens, events):
    rows, exclusions = formation_rows(volume, opens, events)
    groups = {"pooled": aggregate(list(rows.values())),
              "2020-2021": aggregate([r for d,r in rows.items() if d < "2022"]),
              "2022-2023": aggregate([r for d,r in rows.items() if d >= "2022"])}
    paired_gate = all(groups[k]["coverage"] >= .85 for k in ("2020-2021","2022-2023"))
    advance = (paired_gate
               and all(groups[k]["low_minus_high"] > 0 for k in ("2020-2021","2022-2023"))
               and groups["pooled"]["low_minus_high_ci95"][0] > 0
               and groups["pooled"]["low_minus_universe"] > 0)
    return dict(groups=groups, excluded_formations=exclusions, coverage_pass=paired_gate, advance=advance)


if __name__ == "__main__":
    require_review_complete(BASE, read_records(BASE/"cycles.jsonl"))
    digests = dict(
        volume=json.loads((OUT/"VOLUME_QUALITY.json").read_text())["input_sha256"],
        prices=json.loads((OUT/"PRICE_QUALITY.json").read_text())["input_sha256"],
        entitlements="686de886158441fca0812958a9b5d83c6324bbeaafb121b9854cd3570ce63db0",
    )
    result = evaluate(frozen("finra_raw_volume_inputs.json", digests["volume"]),
                      frozen("finra_raw_adjusted_opens.json", digests["prices"]),
                      frozen("finra_raw_entitlement_opens.json", digests["entitlements"]))
    payload = json.dumps(dict(input_sha256=digests, **result), indent=2, allow_nan=False)+"\n"
    (OUT/"RESULTS.json").write_text(payload, encoding="utf-8")
    print(json.dumps({**result, "excluded_formations": len(result["excluded_formations"])}, indent=2))
