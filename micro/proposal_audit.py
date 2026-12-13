"""Independent structural checks. A pass establishes minimum fields only."""
import json
from pathlib import Path
import re
import sqlite3

EMPTY={"none","n/a","na","not available","unknown","unspecified","no","null","-"}


def compatible(facts):
    momentum=r"momentum|mom6m|intermediate.return|skip.month"
    reversal=r"reversal|reversion|contrarian"
    volatility=r"volatility|variance|realized risk"
    patterns={"high":[r"52.week|252.day|prior high|high proximity|52w"],
              "skip":[momentum],"reversal":[reversal],"strength":[momentum,volatility],
              "pressure":[reversal,r"volume|order flow"],"liquidity":[reversal,volatility]}
    matches={k:[n for n,v in facts.items() if n.isdigit() and all(re.search(p,v,re.I) for p in ps)]
             for k,ps in patterns.items()}
    return {k:v for k,v in matches.items() if v}


def issues(reply,facts):
    reasons=[]
    if reply.get("kind")=="pressure" and not any(re.search(r"volume|turnover|order flow",v,re.I) for v in facts.values()):
        reasons.append("no volume mechanism in source")
    for field in ("mechanism","alternative","condition","falsification","required"):
        value=reply.get(field)
        if not isinstance(value,str) or not value.strip() or value.strip(" .").lower() in EMPTY:
            reasons.append("missing "+field)
        elif len(value)>45 and any(value.casefold() in fact.casefold() for fact in facts.values()):
            reasons.append("copied "+field)
    mechanism=reply.get("mechanism","")
    if not set(re.findall(r"(?<!\d)\d{1,4}(?!\d)",mechanism)).intersection(facts):
        reasons.append("no parent cycle in mechanism")
    if not re.search(r"\b(price|prices|close|closes|closing|returns?|daily|bars|ohlcv)\b",
                     reply.get("required",""),re.I):
        reasons.append("missing daily price input")
    if reply.get("kind")=="pressure" and "volume" not in reply.get("required","").lower():
        reasons.append("missing volume")
    if not re.search(r"gain|improv|cost|fail|negative|positive|zero|reject|increment|outperform|\bic\b|underperform|weaker",
                     reply.get("falsification",""),re.I):
        reasons.append("no measurable rejection criterion")
    return reasons


def report(db):
    audit={}
    for key,raw,packet,trial in db.execute("""select a.id,a.proposal,t.packet,a.trial
            from attempts a join tasks t on a.id=t.id join stages s on s.id=t.id
            where s.stage='synthesis' order by a.id"""):
        r=json.loads(raw)
        if "formula" not in r:
            continue
        errors=issues(r["interpretation"],json.loads(packet)["facts"])
        audit[key]=dict(trial=trial,issues=errors,disposition="quarantine" if errors else "requires source review")
    return audit


if __name__=="__main__":
    path=Path(__file__).resolve().parent/"state/lab.db"
    db=sqlite3.connect(path.as_uri()+"?mode=ro",uri=True)
    print(json.dumps(report(db),indent=2))
