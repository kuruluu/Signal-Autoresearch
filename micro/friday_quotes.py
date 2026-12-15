"""Literal bounded snapshot requests for the paired Friday protocol."""
from datetime import date,datetime,timedelta,timezone
from collections import Counter
import json
import sys
import numpy as np
import quote_source as q
import translation as tr

ROOT=q.CACHE.parent/"friday_quotes_1"


def schedule():
    raw=q.SPY.read_bytes()
    if q.src.digest(raw)!=q.SPY_SHA:
        raise ValueError("calendar drift")
    days={date.fromisoformat(d) for d in json.loads(raw)["opens"] if "2019-01-01"<=d<="2023-12-29"}
    pairs=[(d-timedelta(days=7),d) for d in sorted(days)
           if d.weekday()==4 and 15<=d.day<=21 and d-timedelta(days=7) in days]
    assert len(pairs)==57
    return pairs


def snapshot(day,clock,client):
    if not date(2019,1,1)<=day<=date(2023,12,29) or day.weekday()!=4 or clock not in ("09:35","15:55"):
        raise ValueError("outside scope")
    end=datetime.fromisoformat(f"{day}T{clock}").replace(tzinfo=q.ZONE).astimezone(timezone.utc)
    fmt="%Y-%m-%dT%H:%M:%SZ"
    args=dict(symbols=",".join(q.SYMBOLS),feed="sip",asof="-",sort="asc",limit=10000,
              start=(end-timedelta(seconds=10)).strftime(fmt),end=end.strftime(fmt))
    path=ROOT/f"{day}_{clock.replace(':','')}.json"
    if not path.exists():
        if client is None:
            raise FileNotFoundError(path)
        rows=q.retrieve(client,args)
        items={}
        for s,updates in rows.items():
            status,_=q.select(updates,args)
            last=[r for r in updates if r["t"][:19]<args["end"][:19]][-1:]
            items[s]=[status,last]
        ROOT.mkdir(parents=True,exist_ok=True)
        q.src.store(path,json.dumps([args,items],sort_keys=True,allow_nan=False).encode())
    raw=path.read_bytes()
    query,items=json.loads(raw)
    assert query==args and sorted(items)==q.SYMBOLS
    costs=[]
    reasons=Counter()
    for s in q.SYMBOLS:
        status,last=items[s]
        state,v=q.select(last,args)
        assert state==status
        reasons[state]+=1
        costs.append(v["cost"] if v else np.nan)
    return np.array(costs),reasons,q.src.digest(raw)


def run(check,fetch):
    check()
    pairs=schedule()
    client=q.src.Alpaca() if fetch else None
    out={}
    for clock in ("09:35","15:55"):
        vals=[]
        counts=[Counter(),Counter()]
        pins=[]
        coverage=[]
        for i,pair in enumerate(pairs):
            if i%5==0:
                check()
            costs=[]
            for j,d in enumerate(pair):
                row,reasons,pin=snapshot(d,clock,client)
                costs.append(row)
                counts[j].update(reasons)
                pins.append(pin)
            use=np.isfinite(costs).all(0)
            coverage.append(int(use.sum()))
            vals.append(np.array(costs)[:,use].mean(1) if use.sum()>=6 else [np.nan,np.nan])
        a,b=np.array(vals).T
        v=a-b
        n=len(v)
        keep=np.isfinite(v)
        if keep.sum()<15:
            raise ValueError("insufficient pairs")
        ix=((np.random.default_rng(873).integers(n,size=(5000,19,1))+np.arange(3))%n).reshape(5000,n)
        draws=np.nanmean(v[ix],axis=1)
        assert np.isfinite(draws).all()
        p=min(1.,float(2*(1+(draws>=2*np.nanmean(v)).sum())/5001))
        groups=[np.arange(n),*np.array_split(np.arange(n),2),np.array([d.month%3!=0 for _,d in pairs])]
        g=[float(np.nanmean(v[subset])) for subset in groups]
        out[clock]=dict(pin=q.src.digest("".join(pins).encode()),counts=counts,coverage=coverage,
                        valid=int(keep.sum()),prior=float(np.nanmean(a)),third=float(np.nanmean(b)),
                        savings=g,adjusted_p=p,passes=bool(keep.mean()>=.8 and min(g)>0 and g[0]>=.1 and p<=.05))
    check()
    return out


if __name__=="__main__":
    report=run(tr.idle_check(),"--fetch" in sys.argv)
    path=tr.HERE/"friday_quotes_result.json"
    if path.exists() and json.loads(path.read_bytes())!=report:
        raise ValueError("replay drift")
    path.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    for k,v in report.items():
        print(k,v["valid"],v["savings"],v["adjusted_p"])
