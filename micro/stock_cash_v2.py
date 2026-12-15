"""Replay with late cash, retaining original outcomes and registrations."""
import json
import sqlite3
from pathlib import Path
from unittest.mock import patch
import numpy as np
import discovery
import stock_pair as pair
import stock_q4
import translation

rev=pair.revisit
sr=rev.sr
HERE=Path(__file__).resolve().parent


def historical(inputs,check):
    cells={}
    def observe(day,group,*args):
        cells.setdefault(day,{})[group]=pair.cell(*args)
    # The historical runners load data internally. Override just that provider
    # for this process and restore it even if comparison fails.
    with patch.object(sr,"inputs",return_value=inputs):
        check()
        ranks=rev.run(observe)
        check()
        reversal=sr.run(True)
    check()
    return ranks,reversal,pair.summarize(cells)


def rank_summary(a):
    path=a.mean(1)
    return dict(bounds=path.mean(0).tolist(),lower=discovery.screen(path[:,0],4))


def calendar(data,first,check):
    days,bars,eligible,cash,structural=data
    start=days.index(first)
    groups=sorted(eligible[first])
    spy=json.loads(sr.coverage.SPY.read_bytes())["opens"]
    rows=[]
    for i in range(start,len(days)-6,5):
        if len(rows)%4==0:
            check()
        m=np.array([spy[d] for d in days[i-60:i+1]])
        m=m[1:]/m[:-1]-1
        cells=[]
        for g in groups:
            names=[s for s in eligible[days[i]][g] if not any(
                days[i-251]<d<=days[i] and posted<=days[i] and k!="ambiguous cash"
                for d,posted,k in structural.get(s,()))]
            x=np.array([rev.features(bars[s],days,i,m) for s in names]).T
            y=np.array([sr.outcome(s,days[i+1],days[i+6],bars,cash,structural)[0]
                        for s in names],float)
            out=pair.cell(*x[:3],y)
            for name,v in zip(rev.NAMES,x[1:]):
                design=np.column_stack([np.ones(len(names)),sr.unit_rank(x[0])])
                z=sr.unit_rank(v)
                residual=discovery.unit(z-design@np.linalg.lstsq(design,z,rcond=None)[0])
                out[name]=rev.bounded(residual,y)
            cells.append(out)
        rows.append(cells)
    stats={k:rank_summary(np.array([[r[k] for r in day] for day in rows]))
           for k in rows[0][0] if k!='correlation'}
    lead=all(stats[k]["lower"]["watch"] and stats[k]["lower"]["mean"]>.01
             for k in ("momentum","proximity")) and all(
             stats[k]["bounds"][0]>0 for k in ("vs_momentum","vs_proximity"))
    return dict(dates=len(rows),stats=stats,complementary=lead)


def run(check):
    check()
    db=sqlite3.connect((HERE/"state/lab.db").as_uri()+"?mode=ro",uri=True)
    packet,raw=db.execute("select packet,result from tasks where id=? and status='done'",(pair.KEY,)).fetchone()
    if json.loads(packet)["spec"]!=pair.spec():
        raise ValueError("old specification changed")
    old=sr.inputs(True)
    ranks,reverse,combined=historical(old,check)
    if (ranks!=json.loads((HERE/"stocks_v2.json").read_bytes()) or
        reverse!=json.loads((HERE/"stock_reversal_repaired.json").read_bytes()) or
        combined!=json.loads(raw)):
        raise ValueError("historical replay mismatch")
    path,meta=stock_q4.extension(check)
    if meta["prior_added"]!=85:
        raise ValueError("cash reconciliation drift")
    days=old[0][0]
    # Share all original inputs except the corrected entitlement map.
    data=(*old[0][:3],path[3],old[0][4])
    if days!=path[0][:len(days)]:
        raise ValueError("calendar drift")
    amended=dict(old[2],correction="late cash v2",prior_added=85,extension=meta["quarter_hash"])
    a,b,c=historical((data,old[1],amended),check)
    audit=calendar(data,"2023-01-03",check)
    for name,s in audit["stats"].items():
        expected=a["studies"][name]["residual_bounds"] if name in rev.NAMES else c["metrics"][name]["bounds"]
        np.testing.assert_allclose(s["bounds"],expected,atol=1e-12,rtol=0)
    if audit["complementary"]!=c["metrics"]["complementary"]:
        raise ValueError("pair drift")
    for k,v in b["tests"].items():
        if v["outcomes"]!=reverse["tests"][k]["outcomes"]:
            raise ValueError("censoring changed")
    later=calendar(path,stock_q4.source.src.FIRST,check)
    if later["dates"]!=12:
        raise ValueError("quarter drift")
    check()
    return dict(ranks=a,reversal=b,pair=c,quarter=later,promotion=False)


if __name__=="__main__":
    result=run(translation.idle_check())
    dest=HERE/"stock_cash_v2_result.json"
    if dest.exists() and result!=json.loads(dest.read_bytes()):
        raise ValueError("replay drift")
    dest.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    for name,r in result["ranks"]["studies"].items():
        print(name,r["lower_screen"],result["quarter"]["stats"][name]["lower"])
    print("pair",result["pair"]["metrics"]["complementary"],result["quarter"]["complementary"])
