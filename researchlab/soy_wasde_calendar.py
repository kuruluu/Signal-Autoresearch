"""Freeze WASDE inventory labels and matched SOYB sessions before prices."""
import hashlib
import json
from collections import Counter
from datetime import date, timedelta
from statistics import median

from paperlab.broker import Alpaca
from researchlab.soy_wasde_capture import DIRECTORY

START, END = "2018-01-01", "2023-12-31"


def marketing_year(day):
    year = day.year if day.month >= 9 else day.year - 1
    return f"{year}/{(year + 1) % 100:02}"


def ratio(values):
    return values["Ending Stocks"] / values["Use, Total"]


def calendar(panel, sessions):
    releases = sorted(panel)
    full = {row["date"] for row in sessions if (row["open"], row["close"]) == ("09:30", "16:00")}
    if len(releases) != 95 or any(not "2016-01-01" <= d <= END for d in releases):
        raise ValueError("Unverified release calendar")
    reserved = set(releases)
    history = []
    rows = []
    for i, release in enumerate(releases):
        day = date.fromisoformat(release)
        year = marketing_year(day)
        if day.year >= 2018:
            if len(history[:-1]) < 23:
                raise ValueError(f"Insufficient regime history: {release}")
            prior = ratio(panel[releases[i-1]][year])
            current = ratio(panel[release][year])
            control = None
            if release in full:
                choices = ((day + timedelta(days=n)).isoformat() for n in (-7, 7, -14, 14))
                control = next((d for d in choices if START <= d <= END and d in full
                                and d not in reserved), None)
            if control:
                reserved.add(control)
            rows.append(dict(
                release=release, previous_release=releases[i-1], control=control,
                marketing_year=year, low=prior < median(history[:-1]),
                revision_direction=(current > prior) - (current < prior),
            ))
        history.append(ratio(panel[release][year]))
    return rows


if __name__ == "__main__":
    vintage = (DIRECTORY / "soybean_raw_vintages.json").read_bytes()
    rows = calendar(json.loads(vintage), Alpaca().calendar(START, END))
    path = DIRECTORY / "frozen_calendar.json"
    payload = json.dumps(rows, indent=2) + "\n"
    if path.exists() and path.read_text(encoding="utf-8") != payload:
        raise ValueError("Frozen match has changed")
    path.write_text(payload, encoding="utf-8")
    audit = {
        "release_count": len(rows), "matched": sum(bool(r["control"]) for r in rows),
        "matched_regimes": dict(Counter("low" if r["low"] else "ordinary" for r in rows if r["control"])),
        "calendar_sha256": hashlib.sha256(payload.encode()).hexdigest(),
        "vintages_sha256": hashlib.sha256(vintage).hexdigest(),
    }
    (DIRECTORY / "calendar_quality.json").write_text(json.dumps(audit, indent=2)+"\n", encoding="utf-8")
    print(audit)
