"""Join pre-2024 Schedule 13D accession metadata to candidate subject identities."""
from collections import Counter
from datetime import datetime
import json
from pathlib import Path
import re
from time import sleep
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

from paperlab.broker import Alpaca
from researchlab.research_review import read_records, require_review_complete

BASE = Path("research/replication_first")
OUT = BASE/"activist_13d_audit"
NY = ZoneInfo("America/New_York")


def accession_search(filing, filer):
    query = urlencode(dict(dateRange="custom",startdt=filing,enddt=filing,
                           forms="SC 13D",ciks=f"{filer:010}"))
    request = Request("https://efts.sec.gov/LATEST/search-index?"+query,
                      headers={"User-Agent":"Mozilla/5.0"})
    sleep(.22)
    with urlopen(request,timeout=10) as response:
        return json.load(response)["hits"]["hits"]


def find_subject(accession, event, known_filers):
    matches = {}
    for hit in accession_search(event["filing"],event["filers"][0]):
        doc = hit["_source"]
        if doc["adsh"]!=accession or hit["_id"].split(":",1)[-1]!=event["document"]:
            continue
        if doc["file_date"]!=event["filing"] or doc["form"]!="SC 13D":
            raise ValueError("Accession conflicts with required filing scope")
        ciks,display = doc["ciks"],doc["display_names"]
        if len(ciks)!=len(display) or not ciks or int(ciks[0]) in known_filers:
            continue
        # First listed subject is the index convention corroborated in the pilot.
        tokens = re.findall(r"\(([\w., -]+)\)",display[0])
        symbol = tokens[-2] if len(tokens)>=2 and tokens[-1].startswith("CIK ") else None
        if symbol and not re.fullmatch(r"[A-Z0-9. -]{1,15}",symbol):
            symbol=None
        matches[(ciks[0],display[0])]=symbol
    if len(matches)!=1:
        raise ValueError("Unique subject index row unavailable")
    (cik,name),symbol=next(iter(matches.items()))
    return dict(subject_cik=cik,subject_display=name,ticker_metadata=symbol)


if __name__=="__main__":
    require_review_complete(BASE,read_records(BASE/"cycles.jsonl"))
    raw=json.loads((OUT/"activist_raw_metadata.json").read_text(encoding="utf-8"))
    known={i for event in raw.values() for i in event["filers"]}
    calendar={r["date"]:r for r in Alpaca("sip").calendar("2016-01-01","2023-12-31")}
    output={}
    errors={}
    for accession,event in sorted(raw.items()):
        try:
            accepted=datetime.fromisoformat(event["accepted"].replace("Z","+00:00"))
            if accepted.tzinfo is None:
                raise ValueError("Unqualified acceptance clock")
            local=accepted.astimezone(NY)
            day=local.date().isoformat()
            if not "2016-01-01"<=day<="2023-12-31":
                raise ValueError("Eastern acceptance outside bounded period")
            session=calendar.get(day)
            clock=local.strftime("%H:%M:%S")
            bucket=("non_session" if session is None else
                    "premarket" if clock<session["open"]+":00" else
                    "regular" if clock<session["close"]+":00" else "after_close")
            subject=find_subject(accession,event,known)
            output[accession]=dict(**event,**subject,accepted_eastern=local.isoformat(),bucket=bucket)
        except (OSError,ValueError,KeyError) as exc:
            errors[accession]=str(exc)
    quality=dict(total=len(raw),mapped=len(output),subject_ticker_labels=sum(bool(r["ticker_metadata"]) for r in output.values()),
                 timestamp_sessions=dict(Counter(r["bucket"] for r in output.values())),errors=errors)
    (OUT/"activist_raw_subject_join.json").write_text(json.dumps(output,sort_keys=True)+"\n",encoding="utf-8")
    (OUT/"SUBJECT_QUALITY.json").write_text(json.dumps(quality,indent=2)+"\n",encoding="utf-8")
    print(quality)
