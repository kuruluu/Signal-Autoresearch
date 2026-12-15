"""Matched SPY risk sizing with local FIFO histories."""
import csv
import json
import math
import numpy as np
import ledger
import spy_range_audit as audit
tr=audit.tr


def book(data,grid,weights,name,bps,delay,check,observer=None,return_observer=None):
    days,o,c,div,events=data
    start,end=grid[0]+1+delay,grid[-1]+6+delay
    cost=bps/10000
    h=ledger.History(name,cost,days,["SPY"],events,3)
    held=0
    cash=10000.
    due={}
    claims=0.
    curve=[cash]
    exposure=[]
    orders={}
    for i in range(grid[0],end+1):
        if i%1000==0:
            check()
        h.day(i)
        claims+=held*div[i]
        cash+=due.pop(i,0.)
        if i==end:
            orders[i]=(-held,0.)
        if i in orders:
            qty,limit=orders[i]
            missed=qty>0 and o[i]>limit
            h.order(i,0,qty,float(o[i]),limit,missed)
            if not missed:
                if qty>0:
                    cash-=qty*o[i]*(1+cost)
                elif qty<0:
                    due[i+3]=-qty*o[i]*(1-cost)
                held+=qty
        assert held>=0 and cash>=-1e-8
        nav=cash+claims+sum(due.values())+held*c[i]
        if i in weights:
            limit=math.floor(c[i]*102+1e-9)/100
            q=math.floor(nav*weights[i]/c[i])-held
            q=min(q,math.floor(max(cash,0)/(limit*(1+cost))))
            orders[i+1+delay]=(q,limit)
            if observer is not None:
                observer(name,i,nav,held,cash,q,limit,delay)
        if i>=start:
            curve.append(nav)
            if i<end:
                exposure.append(held*c[i]/nav)
    assert not held
    h.finish(nav)
    v=np.array(curve)
    r=v[1:]/v[:-1]-1
    if return_observer is not None:
        return_observer(r.copy())
    return dict(**h.summary,cagr=float((nav/10000)**(252/(end-start))-1),
                vol=float(r.std(ddof=1)*np.sqrt(252)),drawdown=float(max(1-v/np.maximum.accumulate(v))),
                exposure=float(np.mean(exposure)),dividend_claims=float(claims))


def run(check,observer=None,forecast_observer=None,diagnostic=None):
    plans={}
    def observe(i,k,lv):
        if forecast_observer is not None:
            forecast_observer(i,k,lv)
        weights=plans.setdefault(i,[])
        assert k==len(weights)
        weights.append(min(1.,.15/math.sqrt(252*math.exp(lv))))
    ref=audit.run(check,observe,diagnostic)
    assert ref==json.loads((tr.HERE/"spy_range_audit_result.json").read_bytes())
    days,o,div=audit.sr.mh.inputs()
    with open("research/replication_first/p118_execution_inputs/SPY_1993_2023.csv") as f:
        c=np.array([float(r["close"]) for r in csv.DictReader(f)])
    events={d:[(0,None,float(v))] for d,v in zip(days,div) if v}
    data=days,o,c,div,events
    result={}
    for period in ("earlier","later"):
        grid=[i for i in plans if i+7<len(days) and
              (days[i]<"2016")== (days[i+7]<"2016")== (period=="earlier")]
        assert np.all(np.diff(grid)==5)
        reports={}
        for bps,delay in ((0,0),(5,0),(15,0),(15,1)):
            check()
            key=f"{bps}bp-delay{delay}"
            row={}
            for k,label in enumerate(("base","range","passive")):
                w={i:plans[i][k] for i in grid} if k<2 else {grid[0]:1.}
                row[label]=book(data,grid,w,f"{period}-{label}-{key}",bps,delay,check,
                                observer if bps==15 and k<2 else None)
            a,b=row["base"],row["range"]
            row["passes"]=a["vol"]-b["vol"]>=.01 and b["drawdown"]<=a["drawdown"] and b["cagr"]>=a["cagr"]-.01
            reports[key]=row
        result[period]=dict(first=days[grid[0]],last=days[grid[-1]],decisions=len(grid),
                            passes=all(reports[f"15bp-delay{d}"]["passes"] for d in (0,1)),books=reports)
    check()
    return result


if __name__=="__main__":
    check=tr.idle_check()
    with ledger.capture("spy-range-book"):
        result=run(check)
        path=tr.HERE/"spy_range_book_result.json"
        if path.exists():
            assert json.loads(path.read_bytes())==result
        path.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print({k:v["passes"] for k,v in result.items()})
