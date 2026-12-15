"""Frozen opening-auction feasibility scenario. No broker interface."""
from bisect import bisect_right
import json
import math
import ledger
import numpy as np
import diagnostics
import formula
import panel
import reviewed

COST=.0015

def spec():
    return {name:reviewed.digest(reviewed.HERE/name) for name in
            ("PREOPEN.md","preopen.py","diagnostics.py","panel.py","formula.py")}

def reserve(previous,held,target,cash):
    if not np.isfinite(previous).all() or min(previous)<=0 or cash<0:
        raise ValueError("invalid pre-open state")
    limits=np.floor(np.asarray(previous)*102+1e-9)/100
    orders=[]
    for j,limit in enumerate(limits):
        delta=int(target[j]-held[j])
        unit=limit*(1+COST)
        qty=min(delta,int(cash//unit))
        cash-=max(qty,0)*unit
        orders.append((qty,float(limit)))
    if cash<0:
        raise ValueError("unfunded reservation")
    return orders

@ledger.automatic
def replay(data,t,scores,basket=False,trace=None,label='preopen'):
    _,days,opens,closes,events=data[:5]
    if scores.shape!=(len(t),9) or not np.isfinite(scores).all():
        raise ValueError("invalid ranks")
    plans={int(i+1):np.arange(9) if basket else np.argsort(-row,kind="stable")[:3]
           for i,row in zip(t,scores)}
    cash=10000.
    equity=[cash]
    held=np.zeros(9,dtype=int)
    unsettled={}
    turnover=0.
    requested=missed=0
    end=int(t[-1]+6)
    h=ledger.book(data,label,COST)
    for i in range(min(plans),end+1):
        if h: h.day(i)
        for j,pay,rate in events.get(days[i],()):
            release=bisect_right(days,pay)
            unsettled[release]=unsettled.get(release,0.)+float(rate*held[j])
        cash+=unsettled.pop(i,0.)
        if i in plans:
            ids=plans[i]
            target=np.zeros(9,dtype=int)
            target[ids]=np.floor(equity[-1]/len(ids)/closes[i-1,ids]).astype(int)
        if i==end:
            target=np.zeros(9,dtype=int)
        orders=reserve(closes[i-1],held,target,cash)
        if trace is not None:
            trace.append((i,cash,tuple(orders)))
        for j,(qty,limit) in enumerate(orders):
            px=float(opens[i,j])
            if not math.isfinite(px) or px<=0:
                raise ValueError("invalid opening print")
            if qty>0:
                requested+=qty
                if px>=limit:
                    if h: h.order(i,j,qty,px,limit,True)
                    missed+=qty
                    continue
                cash-=qty*px*(1+COST)
            elif qty<0:
                unsettled[i+2]=unsettled.get(i+2,0.)-qty*px*(1-COST)
            turnover+=abs(qty)*px
            if h: h.order(i,j,qty,px,limit)
            held[j]+=qty
        if cash<0 or min(held)<0:
            raise ValueError("unfunded")
        equity.append(float(cash+sum(unsettled.values())+held@closes[i]))
    if h: h.finish(equity[-1])
    if held.any():
        raise ValueError("terminal position")
    return dict(ending=equity[-1],cagr=(equity[-1]/10000)**(252/(len(equity)-2))-1,
                drawdown=float(max(1-equity/np.maximum.accumulate(equity))),
                fees=turnover*COST,turnover=turnover,requested=requested,missed=missed)

@ledger.automatic
def passive(data,t):
    days,spy=data[1],data[-1]
    ds=days[t[0]+1:t[-1]+7]
    orders=reserve([spy["opens"][days[t[0]]]], [0],[1000000],10000.)
    qty,limit=orders[0]
    prices=np.array([spy["opens"][d] for d in ds])
    n=qty if prices[0]<limit else 0
    curve=10000+n*(prices-prices[0]*(1+COST)+np.cumsum([0]+[spy["dividends"].get(d,0) for d in ds[1:]]))
    curve[-1]-=n*prices[-1]*COST
    ledger.spy(ds,prices,spy,n,COST,curve[-1],qty,limit)
    curve=np.r_[10000,curve]
    return dict(shares=n,missed=qty-n,ending=float(curve[-1]),fees=float(n*COST*(prices[0]+prices[-1])),
                cagr=float((curve[-1]/10000)**(252/(len(ds)-1))-1),
                open_drawdown=float(max(1-curve/np.maximum.accumulate(curve))))

def enqueue(db,add,parent,trial,diag):
    raw,old=db.execute("select registration,result from experiments where id=?",(trial,)).fetchone()
    add(db,parent+".O1",parent,"preopen",trial,
        dict(trial=trial,spec=spec(),evidence=formula.digest([raw,old,diag])))

def run(db,p):
    if p["spec"]!=spec():
        raise ValueError("pre-open protocol drift")
    raw,old=db.execute("select registration,result from experiments where id=?",(p["trial"],)).fetchone()
    reg,legacy=json.loads(raw),json.loads(old)
    parent=db.execute("select result from tasks where id=? and status='done'",(p["parent"],)).fetchone()
    if not parent or formula.digest([raw,old,json.loads(parent[0])])!=p["evidence"]:
        raise ValueError("parent drift")
    data=panel.panel()
    if reg["protocol"]!=panel.PROTOCOL or panel.audit(data)["exclusions"]:
        raise ValueError("sector data drift")
    t=np.arange(next(i for i,d in enumerate(data[1]) if d>="2019"),len(data[1])-21,5)
    x=diagnostics.features(reg,data,t)
    kind=reg["kind"]
    scores,_=diagnostics.walk(x,panel.labels(data[2],data[6],t,5))
    books={name:replay(data,t,x[key],name=="basket",label=name) for name,key in
           (("candidate",kind),("momentum","momentum"),("basket","momentum"))}
    books["spy"]=passive(data,t)
    books["spy_late"]=passive(data,t[78:])
    for key in ("ridge","without_"+kind):
        books[key]=replay(data,t[78:],scores[key],label=key)
    metrics={}
    for key in ("momentum","basket","spy"):
        metrics["vs_"+key]=books["candidate"]["cagr"]-books[key]["cagr"]
    metrics["ridge_gain"]=books["ridge"]["cagr"]-books["without_"+kind]["cagr"]
    metrics["ridge_vs_spy"]=books["ridge"]["cagr"]-books["spy_late"]["cagr"]
    metrics["change_vs_momentum"]=metrics["vs_momentum"]-legacy["incremental_cagr"]["15"]
    metrics["change_ridge_gain"]=metrics["ridge_gain"]-json.loads(parent[0])["metrics"]["without_"+kind]["ridge_minus_cagr"]
    return dict(status="sensitivity only",trial=p["trial"],metrics=metrics,books=books,promotion=False)
