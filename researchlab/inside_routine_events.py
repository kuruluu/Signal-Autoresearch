"""Freeze filing groups and entry/exit sessions for the insider diagnostic."""
import hashlib
import json
from bisect import bisect_right
from collections import Counter

import pandas as pd

from paperlab.broker import Alpaca
from researchlab.inside_routine_capture import DIRECTORY

START, END = "2019-11-01", "2023-12-31"


def freeze(mapping, tagged, sessions):
    ciks = Counter(row["cik_candidates"][0] for row in mapping
                   if len(row["cik_candidates"]) == 1)
    cik = tagged["ISSUERCIK"].str.lstrip("0")
    ticker = tagged["ISSUERTRADINGSYMBOL"].fillna("").str.strip().str.upper()
    common = tagged["SECURITY_TITLE"].fillna("").str.contains(
        r"\b(?:common|ordinary)\b", case=False
    )
    eligible = tagged.assign(cik=cik, ticker=ticker)
    eligible = eligible.loc[cik.map(ciks).eq(1) & ticker.str.fullmatch("[A-Z]{1,5}") & common]
    events = []
    excluded = Counter()
    for (issuer, symbol, stamp), rows in eligible.groupby(["cik", "ticker", "filing"]):
        groups = rows["routine"].unique()
        if len(groups) != 1:
            excluded["mixed"] += 1
            continue
        filing = stamp.date().isoformat()
        index = bisect_right(sessions, filing)
        if index < 21 or index + 20 >= len(sessions):
            excluded["outside_full_window"] += 1
            continue
        events.append(dict(cik=issuer, ticker=symbol, filing=filing, routine=bool(groups[0]),
                           entry=sessions[index], exit=sessions[index + 20]))
    return sorted(events, key=lambda r: (r["filing"], r["ticker"], r["cik"])), dict(excluded)


if __name__ == "__main__":
    rows = Alpaca().calendar(START, END)
    sessions = [row["date"] for row in rows]
    if sessions != sorted(set(sessions)) or not all(START <= d <= END for d in sessions):
        raise ValueError("Invalid calendar")
    mapping = json.loads((DIRECTORY/"insider_raw_identifier_map.json").read_text())
    tagged = pd.read_parquet(DIRECTORY/"insider_raw_tagged_candidates.parquet")
    events, exclusions = freeze(mapping, tagged, sessions)
    payload = json.dumps(dict(events=events, sessions=sessions), indent=2) + "\n"
    path = DIRECTORY / "insider_raw_frozen_events.json"
    if path.exists() and path.read_text(encoding="utf-8") != payload:
        raise ValueError("Frozen event list changed")
    path.write_text(payload, encoding="utf-8")
    result = dict(events=len(events), tickers=len({r["ticker"] for r in events}),
                  counts=dict(Counter("routine" if r["routine"] else "opportunistic" for r in events)),
                  exclusions=exclusions, canonical_sha256=hashlib.sha256(payload.encode()).hexdigest())
    (DIRECTORY/"event_quality.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(result)
