"""Capture and audit adjusted opens for the registered FINRA cohort."""
import hashlib
import json

from paperlab.broker import Alpaca
from researchlab.finra_short_volume_capture import BASE, OUT, ROSTER, START, END, BOUNDARY
from researchlab.muni_cef_capture import pages
from researchlab.research_review import read_records, require_review_complete

# First regular-way ex-distribution dates corroborated in issuer filings.
EVENTS = {"PFE": ("2020-11-17", "Viatris"), "MRK": ("2021-06-03", "Organon"),
          "IBM": ("2021-11-04", "Kyndryl")}
ENTITLEMENTS = {"PFE": ("VTRS", .124079), "MRK": ("OGN", .1), "IBM": ("KD", .2)}


def opens(broker, symbols, adjustment):
    params = dict(symbols=",".join(symbols), start=START, end=END, timeframe="1Day",
                  feed="sip", adjustment=adjustment, asof="-", limit=10000)
    result = {symbol: {} for symbol in symbols}
    for page in pages(broker, "/v2/stocks/bars", params):
        for symbol, rows in page["bars"].items():
            for row in rows:
                d = row["t"][:10]
                if d in result[symbol] or not START <= d <= END or row["o"] <= 0:
                    raise ValueError("Invalid bar")
                result[symbol][d] = row["o"]
    return result


def entitlement_opens(broker):
    out = {}
    for parent, (child, ratio) in ENTITLEMENTS.items():
        day, _ = EVENTS[parent]
        response = broker.request("/v2/stocks/bars", dict(
            symbols=f"{parent},{child}", start=day, end=day, timeframe="1Day",
            feed="sip", adjustment="raw", asof="-", limit=10000,
        ), data=True)
        marks = {}
        for symbol in (parent, child):
            rows = response["bars"][symbol]
            if len(rows) != 1 or rows[0]["t"][:10] != day or rows[0]["o"] <= 0:
                raise ValueError(f"Missing regular-way entitlement open: {symbol} {day}")
            marks[symbol] = rows[0]["o"]
        out[parent] = dict(child=child, day=day, ratio=ratio,
                           parent_open=marks[parent], child_open=marks[child])
    return json.dumps(out, sort_keys=True).encode()


if __name__ == "__main__":
    require_review_complete(BASE, read_records(BASE/"cycles.jsonl"))
    broker = Alpaca("sip")
    sessions = [r["date"] for r in broker.calendar(START, END)]
    symbols = (*ROSTER, "RTX")
    adjusted = opens(broker, symbols, "all")
    raw_events = opens(broker, tuple(EVENTS), "raw")
    spin_events = opens(broker, tuple(EVENTS), "spin-off")
    actions = {}
    for symbol, (event, name) in EVENTS.items():
        prev = sessions[sessions.index(event)-1]
        raw = raw_events[symbol]
        all_open = adjusted[symbol]
        spin = spin_events[symbol]
        factor = (spin[event]/raw[event])/(spin[prev]/raw[prev])
        all_factor = (all_open[event]/raw[event])/(all_open[prev]/raw[prev])
        actions[symbol] = dict(event=event, prior=prev, distribution=name,
                               spin_only_factor=factor, all_factor=all_factor,
                               adjustment_detected=abs(factor-1)>.0001)
    adjusted["UTX"] = {**{d:p for d,p in adjusted["UTX"].items() if d<BOUNDARY},
                       **{d:p for d,p in adjusted.pop("RTX").items() if d>=BOUNDARY}}
    missing = {s:len(set(sessions)-set(rows)) for s,rows in adjusted.items()}
    payload = json.dumps(adjusted, sort_keys=True).encode()
    entitlements = entitlement_opens(broker)
    (OUT/"finra_raw_adjusted_opens.json").write_bytes(payload)
    (OUT/"finra_raw_entitlement_opens.json").write_bytes(entitlements)
    quality = dict(input_sha256=hashlib.sha256(payload).hexdigest(),
                   sessions=len(sessions), missing_by_symbol=missing, actions=actions)
    (OUT/"PRICE_QUALITY.json").write_text(json.dumps(quality,indent=2)+"\n",encoding="utf-8")
    print(quality)
