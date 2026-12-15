"""Read-only target checks, with one bounded opt-in clarification per failed advisory."""
import json
import re
import sqlite3
import sys
from pathlib import Path
from maximum_followup import QUESTIONS

HERE=Path(__file__).resolve().parent
TARGETS={
    "asymmetry":("absolute|magnitude|unsigned","absolute five-session move size"),
    "gap":("gap|overnight","opening gap versus intraday risk"),
    "downside":("downside|loss|negative part","five-session loss magnitude"),
    "turnover":("downside|loss|negative part","loss magnitude conditional on extreme-day turnover"),
    "liquidity":("activity|volume|count|turnover","next-session trading activity"),
    "censoring":("missing|unobserved|censor|unknown|bounds","bounds for unknown outcomes")
}


def status(role,r):
    hypothesis=r["hypothesis"].lower()
    if re.search(r"(lower|higher|negative|positive) (relative |expected |future )?returns?\b",hypothesis):
        return "directional_target_review"
    if not re.search(TARGETS[role][0],hypothesis):
        return "missing_target_review"
    return "manual_review"


def run(db,register=False):
    results={}
    with db:
        for role,question in QUESTIONS.items():
            key="D.maximum1."+role
            row=db.execute("select packet,result from tasks where id=? and status='done'",(key,)).fetchone()
            if not row:
                continue
            packet,r=map(json.loads,row)
            if packet["role"]!=question:
                raise ValueError("changed parent")
            issue=status(role,r)
            results[key]=issue
            if issue=="manual_review" or not register:
                continue
            retry="D.maximum_review1."+role
            raw=json.dumps(dict(role="Hypothesis must explicitly name "+TARGETS[role][1]+". "+question,
                definition="Risk or activity only. Do not predict return direction. Use a feasible statistical control.",
                parent=key,limitation="Prior-only 20:00 ET. State a rejection rule. No trades."),sort_keys=True)
            db.execute("insert or ignore into tasks(id,priority,packet) values(?,19,?)",(retry,raw))
            if db.execute("select packet from tasks where id=?",(retry,)).fetchone()[0]!=raw:
                raise ValueError("changed clarification")
        for key,raw in db.execute("select id,result from tasks where id like 'D.maximum_review1.%' and status='done'"):
            results[key]=status(key.split(".")[-1],json.loads(raw))
    return results


if __name__=="__main__":
    assert status("asymmetry",dict(hypothesis="Lower relative returns"))=="directional_target_review"
    assert status("asymmetry",dict(hypothesis="Absolute moves increase"))=="manual_review"
    flag="--register" in sys.argv
    db=sqlite3.connect((HERE/"state/lab.db").as_uri()+("?mode=rw" if flag else "?mode=ro"),uri=True,timeout=15)
    print(run(db,flag))
