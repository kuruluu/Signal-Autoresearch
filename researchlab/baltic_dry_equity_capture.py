"""Freeze the bounded BDI, SPY and rate inputs."""
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
from urllib.request import Request, urlopen

from researchlab.research_review import read_records, require_review_complete

BASE = Path("research/replication_first")
OUT = BASE/"baltic_dry_equity_audit"
GOLD = BASE/"gold_safe_haven_audit"


def bdi():
    audit = json.loads((OUT/"DATA_COVERAGE.json").read_text())
    url = audit["url"]
    with urlopen(url,timeout=12) as response:
        year,month = json.load(response)["variables"]
    labels = dict(zip(year["values"],year["valueTexts"],strict=True))
    keys = [key for key,label in labels.items() if 2011 <= int(label) <= 2023]
    query = {"query":[{"code":year["code"],"selection":{"filter":"item","values":keys}},
                      {"code":month["code"],"selection":{"filter":"item","values":month["values"]}}],
             "response":{"format":"json"}}
    request = Request(url,data=json.dumps(query).encode(),headers={"Content-Type":"application/json"})
    with urlopen(request,timeout=15) as response:
        raw = response.read()
    if sha256(raw).hexdigest() != audit["response_sha256"]:
        raise ValueError("ÅSUB bounded response differs from intake digest")
    rows = json.loads(raw)["data"]
    expected = {(y,m) for y in keys for m in month["values"]}
    if len(rows)!=156 or {tuple(row["key"]) for row in rows} != expected:
        raise ValueError("Unexpected BDI months")
    return {f"{labels[y]}-{month['values'].index(m)+1:02}":float(row["values"][0])
            for row in rows for y,m in [row["key"]]}


def cash():
    start,end = "2015-12-01","2023-12-31"
    url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id=DGS3MO&cosd={start}&coed={end}"
    with urlopen(url,timeout=15) as response:
        raw = response.read()
    rows = list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))
    dates = [r["observation_date"] for r in rows]
    if not dates or dates != sorted(set(dates)) or any(not start <= d <= end for d in dates):
        raise ValueError("Unexpected cash rate dates")
    values = {r["observation_date"]:float(r["DGS3MO"]) for r in rows if r["DGS3MO"] not in ("",".")}
    return values,sha256(raw).hexdigest()


def main():
    require_review_complete(BASE,read_records(BASE/"cycles.jsonl"))
    raw = (GOLD/"gld_shock_raw_inputs.json").read_bytes()
    source = json.loads((GOLD/"INPUT_QUALITY.json").read_text())
    if sha256(raw).hexdigest() != source["input_sha256"]:
        raise ValueError("Frozen action-audited SPY source digest mismatch")
    data = json.loads(raw)
    sessions = data["sessions"]
    opens = {day:pair[0] for day,pair in data["market"]["SPY"].items()}
    dividends = {day:item[0] for day,item in data["dividends"].items()}
    if (len(sessions)!=2012 or set(sessions)!=opens.keys() or sessions != sorted(set(sessions))
            or any(not "2016-01-01" <= d <= "2023-12-31" for d in sessions)
            or min(opens.values()) <= 0 or len(dividends) != 32
            or not dividends.keys() <= opens.keys() or min(dividends.values()) <= 0):
        raise ValueError("Unexpected SPY input coverage")
    levels = bdi()
    rates,digest = cash()
    if min(levels.values()) <= 0 or min(rates.values()) <= -100:
        raise ValueError("Invalid index or cash levels")
    frozen = json.dumps(dict(bdi=levels,rates=rates,sessions=sessions,opens=opens,
                            dividends=dividends),sort_keys=True,allow_nan=False).encode()
    (OUT/"bdi_raw_inputs.json").write_bytes(frozen)
    quality = dict(input_sha256=sha256(frozen).hexdigest(),spy_source_sha256=source["input_sha256"],
                   rates_sha256=digest,spy_sessions=len(sessions),cash_rates=len(rates),
                   bdi_months=len(levels),dividend_events=len(dividends))
    (OUT/"INPUT_QUALITY.json").write_text(json.dumps(quality,indent=2)+"\n")
    print(quality)


if __name__ == "__main__":
    main()
