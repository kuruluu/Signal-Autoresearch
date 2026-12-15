"""Read-only verification and concise report for activity2 tasks."""
import csv
import json
import math
import sqlite3
import re
from pathlib import Path

STATE=Path(__file__).resolve().parent/"state"


def verify(key,books):
    folders=sorted((STATE/"ledgers").glob(key+"-*"),key=lambda f:f.stat().st_mtime)
    folder=folders[-1]
    manifest=json.loads((folder/"index.json").read_bytes())
    assert manifest["task"]==key and len(manifest["books"])==2
    for label,row in zip(("control","trial"),manifest["books"]):
        name=row["id"]
        assert "-"+label+"-" in name
        ref=books[label]
        with (folder/(name+".orders.csv")).open() as file:
            orders=list(csv.DictReader(file))
        with (folder/(name+".matches.csv")).open() as file:
            matches=list(csv.DictReader(file))
        assert all(r["session"]<"2024" for r in orders)
        nav=10000+math.fsum(float(r["net_pnl"]) for r in matches)
        assert abs(nav-ref["ending"])<1e-6
        for metric,col in (("fees","cost"),("turnover","notional")):
            assert abs(math.fsum(float(r[col]) for r in orders)-ref[metric])<1e-6
        assert sum(int(r["requested"])-int(r["filled"]) for r in orders)==ref["missed"]


def design_flags(r):
    """Triage prose only. The frozen numerical target never comes from this text."""
    if r["operator"]=="abstain":
        return ["abstention"]
    flags=[]
    for k in ("mechanism","falsifier"):
        text=r[k].casefold()
        if re.search(r"continuation|reversal|outperform|underperform|positive returns|negative returns",text):
            flags.append(k+" directional language")
        if not re.search(r"absolute|magnitude|volatility|dispersion|size of|large[r]? moves|risk",text):
            flags.append(k+" magnitude target unclear")
    return flags


def report():
    db=sqlite3.connect((STATE/"lab.db").as_uri()+"?mode=ro",uri=True)
    out={}
    for key,status,raw,err in db.execute("""select id,status,result,error from tasks
            where id like 'N.activity2.%' order by rowid"""):
        item=out[key]=dict(status=status)
        if err:
            item["error"]=err
        if status!="done":
            continue
        r=json.loads(raw)
        item.update(operator=r["operator"])
        if r["status"]=="advisory":
            item["review_flags"]=design_flags(r)
        if "books" in r:
            verify(key,r["books"])
            item.update({k:r[k] for k in ("gain","adjusted_p","net_gap","idle_gap","promotion")})
            item.update(checked_books=2,drawdowns={k:v["drawdown"] for k,v in r["books"].items()})
    return out


if __name__=="__main__":
    print(json.dumps(report(),indent=2,allow_nan=False))
