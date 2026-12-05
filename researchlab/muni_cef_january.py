"""Score the preregistered January municipal CEF sponsor diagnostic."""
import json
from collections import defaultdict
from itertools import product
from statistics import mean

from researchlab.muni_cef_capture import DIRECTORY, END, EXITS, FUNDS, START, SYMBOLS

EXCLUDED = {"2021-12", "2022-06"}


def distributions(panel):
    events = defaultdict(list)
    ids = set()
    if panel["other_actions"]:
        raise ValueError("Unresolved split or action")
    for row in panel["distributions"]:
        key = row["symbol"], str(row["id"])
        date, rate = row["ex_date"], float(row["rate"])
        if key in ids or date not in panel["bars"][key[0]] or rate <= 0:
            raise ValueError("Duplicate or invalid distribution")
        ids.add(key)
        events[key[0], date[:7]].append((date, rate))
    for symbol in SYMBOLS:
        months = {date[:7] for date in panel["bars"][symbol]}
        for month in months - EXCLUDED:
            if not events[symbol, month] and not (symbol == "MUB" and month.endswith("-01")):
                raise ValueError(f"Missing monthly distribution for {symbol} {month}")
    return events


def window_return(bars, dates, events):
    entry, exit = dates[0], dates[-1]
    cash = sum(rate for day, rate in events if entry < day <= exit)
    return (bars[exit][1] + cash) / bars[entry][0] - 1


def score(panel):
    events = distributions(panel)
    months = defaultdict(list)
    for date in panel["sessions"]:
        if not START <= date <= END:
            raise ValueError("Session outside registration")
        months[date[:7]].append(date)
    gross, residual = {}, {}
    for month, dates in sorted(months.items()):
        if month in EXCLUDED:
            continue
        active = [s for s in FUNDS if dates[0] <= EXITS.get(s, END)]
        if any(dates[-1] > EXITS.get(s, END) for s in active):
            raise ValueError("Unresolved intra-month merger")
        realized = {s: window_return(panel["bars"][s], dates, events[s, month])
                    for s in [*active, "MUB"]}
        gross[month] = mean(realized[s] for s in active)
        residual[month] = gross[month] - realized["MUB"]
    years = range(2017, 2024)
    paired = {
        y: residual[f"{y}-01"] - mean(value for month, value in residual.items()
                                      if month.startswith(f"{y}-") and not month.endswith("-01"))
        for y in years
    }
    spread = mean(paired.values())
    nulls = [mean(sign * value for sign, value in zip(signs, paired.values()))
             for signs in product((-1, 1), repeat=len(paired))]
    p_value = sum(abs(draw) >= abs(spread) - 1e-14 for draw in nulls) / len(nulls)
    loo = [mean(value for y, value in paired.items() if y != excluded_y) for excluded_y in years]
    january_residual = mean(residual[f"{y}-01"] for y in years)
    return dict(
        months=len(gross), years=len(paired), excluded_months=sorted(EXCLUDED),
        january_gross_bp=10000 * mean(gross[f"{y}-01"] for y in years),
        other_gross_bp=10000 * mean(v for month, v in gross.items() if not month.endswith("-01")),
        january_residual_bp=10000 * january_residual,
        mean_paired_bp=10000 * spread,
        paired_bp={y: 10000 * v for y, v in paired.items()},
        two_sided_sign_flip_p=p_value, leave_one_year_out_bp=[10000 * min(loo), 10000 * max(loo)],
        advance=january_residual > 0 and spread > 0.0025 and p_value <= 0.10 and min(loo) > 0,
    )


if __name__ == "__main__":
    panel = json.loads((DIRECTORY / "muni_raw_panel.json").read_text())
    result = json.dumps(score(panel), indent=2) + "\n"
    (DIRECTORY / "RESULTS.json").write_text(result, encoding="utf-8")
    print(result, end="")
