"""Freeze dated VIXY quote inputs for the registered VIX slope transfer."""
from datetime import datetime, timedelta
from hashlib import sha256
import json
from time import sleep
from zoneinfo import ZoneInfo

from paperlab.broker import Alpaca, ApiError
from researchlab.muni_cef_capture import pages
from researchlab.research_review import read_records, require_review_complete
from researchlab.vix_slope_score import BASE, OUT, load_file

START, END = "2016-01-01", "2019-06-28"
SPLITS = {"2016-07-25": 5, "2017-07-17": 4}
EASTERN = ZoneInfo("America/New_York")


def quote(broker, day):
    start = datetime.fromisoformat(day+"T09:31:00").replace(tzinfo=EASTERN)
    end = start+timedelta(seconds=5)
    params = dict(start=start.isoformat(), end=end.isoformat(), feed="sip",
                  limit=1000, sort="asc")
    for page in pages(broker, "/v2/stocks/VIXY/quotes", params):
        for tick in page.get("quotes") or []:
            stamp = datetime.fromisoformat(tick["t"].replace("Z", "+00:00"))
            if not start <= stamp < end:
                continue
            if 0 < tick["bp"] < tick["ap"] and min(tick["bs"], tick["as"]) > 0:
                return dict(timestamp=tick["t"], bid=tick["bp"], ask=tick["ap"],
                            bid_size=tick["bs"], ask_size=tick["as"])
    return None


def verify_actions(broker, sessions):
    actions = set()
    params = dict(symbols="VIXY", start=START, end=END,
                  types="cash_dividend,forward_split,reverse_split", limit=1000)
    for page in pages(broker, "/v1/corporate-actions", params):
        for kind, rows in page["corporate_actions"].items():
            for action in rows:
                if kind != "reverse_splits":
                    raise ValueError("Unexpected VIXY action")
                actions.add(action["ex_date"])
    if actions != set(SPLITS):
        raise ValueError("VIXY corporate actions do not match known split dates")
    bars = {}
    for adjustment in ("raw", "split"):
        bars[adjustment] = {}
        params = dict(symbols="VIXY", start=START, end=END, feed="sip",
                      timeframe="1Day", adjustment=adjustment, limit=10000)
        for page in pages(broker, "/v2/stocks/bars", params):
            for row in page["bars"]["VIXY"]:
                day = row["t"][:10]
                if day in bars[adjustment] or row["o"] <= 0:
                    raise ValueError("Invalid opening bar")
                bars[adjustment][day] = row["o"]
        if bars[adjustment].keys() != set(sessions):
            raise ValueError("VIXY bar coverage mismatch")
    ratios = {}
    for day, expected in SPLITS.items():
        prior = sessions[sessions.index(day)-1]
        factor = (bars["split"][prior]/bars["raw"][prior]) / (bars["split"][day]/bars["raw"][day])
        if abs(factor/expected-1) > .001:
            raise ValueError("Adjusted bars disagree with split ratio")
        ratios[day] = dict(issuer_ratio=expected, vendor_ratio=factor)
    return ratios


def capture_quotes(broker, sessions):
    cache = OUT/"transfer_raw_quote_progress.jsonl"
    quotes = {}
    if cache.exists():
        for line in cache.read_text().splitlines():
            day, entry = json.loads(line)
            if day not in sessions or day in quotes:
                raise ValueError("Invalid quote capture checkpoint")
            quotes[day] = entry
    with cache.open("a", encoding="utf-8") as writer:
        for day in sessions:
            if day in quotes:
                continue
            for delay in (15, 30, 60, None):
                try:
                    entry = quote(broker, day)
                    break
                except ApiError as error:
                    if error.status != 429 or delay is None:
                        raise
                    sleep(delay)
            quotes[day] = entry
            writer.write(json.dumps([day, entry])+"\n")
            writer.flush()
            sleep(.35)
    return quotes


def main():
    require_review_complete(BASE, read_records(BASE/"cycles.jsonl"))
    historical = json.loads((OUT/"RESULTS.json").read_text())["source_sha256"]
    broker = Alpaca("sip")
    sessions = [row["date"] for row in broker.calendar(START, END)]
    if sessions != sorted(set(sessions)) or len(sessions) != 878:
        raise ValueError("Unexpected calendar coverage")
    if any(not START <= day <= END for day in sessions):
        raise ValueError("Calendar exceeds registered bounds")
    ratios = verify_actions(broker, sessions)
    curve, curve_hash = load_file("vixts.csv", ["1","2","3","6","9","12"], END)
    futures, futures_hash = load_file("vixfut_ret.csv", ["next_return_pct"], "2017-12-29")
    hashes = {"vixts.csv":curve_hash, "vixfut_ret.csv":futures_hash}
    if hashes != historical:
        raise ValueError("Author source hashes differ from historical registration")
    quotes = capture_quotes(broker, sessions)
    data = dict(sessions=sessions, quotes=quotes, split_factors=SPLITS,
                curve=json.loads(curve.to_json(orient="index", date_format="iso",double_precision=15)),
                futures=json.loads(futures.to_json(orient="index", date_format="iso",double_precision=15)))
    raw = json.dumps(data, sort_keys=True, allow_nan=False).encode()
    (OUT/"transfer_raw_inputs.json").write_bytes(raw)
    summary = dict(input_sha256=sha256(raw).hexdigest(), source_sha256=hashes,
                   sessions=len(sessions), quote_days=sum(q is not None for q in quotes.values()),
                   missing_quote_days=[day for day, entry in quotes.items() if entry is None],
                   curve_rows=len(curve), futures_rows=len(futures), splits=ratios)
    (OUT/"INPUT_QUALITY.json").write_text(json.dumps(summary, indent=2)+"\n")
    print(summary)


if __name__ == "__main__":
    main()
