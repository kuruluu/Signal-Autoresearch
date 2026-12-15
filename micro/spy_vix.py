"""Conditional forecast comparison with one-session lagged VIX."""
import hashlib
import csv
import math
import json
import numpy as np
import spy_range_stability as stable
from spy_range_stability import audit,tr

URL="https://fred.stlouisfed.org/graph/fredgraph.csv?id=VIXCLS&cosd=2004-01-01&coed=2023-12-31"
PIN="dcec4b1f3d17ddd7eb723e79ecd7536a411d70f977a447ac73a7e511092c3234"


def source():
    raw=(tr.HERE/"state/vix_2004_2023.csv").read_bytes()
    if hashlib.sha256(raw).hexdigest()!=PIN:
        raise ValueError("FRED vintage mismatch")
    rows=list(csv.DictReader(raw.decode("utf-8-sig").splitlines()))
    ds=[r["observation_date"] for r in rows]
    assert ds==sorted(set(ds)) and "2004"<=ds[0]<ds[-1]<"2024"
    v={r["observation_date"]:float(r["VIXCLS"]) for r in rows if r["VIXCLS"] not in ("",".")}
    assert all(math.isfinite(z) and z>0 for z in v.values())
    return v


def lag(days,i,v):
    d=days[i-1]
    return math.log(v[d]) if d in v else None


def summary(rows):
    dates=[d for d,_ in rows]
    a=np.array([v for _,v in rows])
    base,aug,q,beta=a.T
    diff=base-aug
    n=len(diff)
    years=np.array([d[:4] for d in dates])
    def gain(mask):
        return float(diff[mask].sum()/base[mask].sum())
    ix=((np.random.default_rng(911).integers(n,size=(5000,(n+7)//8,1))+np.arange(8))%n).reshape(5000,-1)[:,:n]
    p=min(1.,float(2*(1+(diff[ix].mean(1)>=2*diff.mean()).sum())/5001))
    halves=[gain(v) for v in np.array_split(np.arange(n),2)]
    worst=min(gain(years!=yr) for yr in np.unique(years))
    g=gain(slice(None))
    return dict(first=dates[0],last=dates[-1],n=n,gain=g,halves=halves,worst=worst,
                qlike=float(q.mean()),slope=float(np.median(beta)),adjusted_p=p,
                omit_five=stable.omit(diff,base)[0],
                passes=bool(g>=.01 and min(halves+[worst,q.mean(),np.median(beta)])>0 and p<=.05))


def run(check,observer=None):
    check()
    audit.sr.sc.controls()
    assert lag(["a","b"],1,{"b":1}) is None
    assert lag(["a","b"],1,{"a":2,"b":3})==lag(["a"],1,{"a":2})
    days,records=audit.build_records()
    v=source()
    sample=[]
    missing=[]
    for i,x,y in records:
        if days[i-1]<"2004":
            continue
        z=lag(days,i,v)
        if z is None:
            missing.append(days[i])
            continue
        assert days[i-1]<days[i] and math.isclose(math.exp(z),v[days[i-1]])
        sample.append((i,[1.,*x,z],y))
    t=np.array([r[0] for r in sample])
    x=np.array([r[1] for r in sample])
    y=np.array([r[2] for r in sample])
    out={"earlier":[],"later":[]}
    for j,i in enumerate(t):
        if j%80==0:
            check()
        n=np.searchsorted(t+6,i)
        if n<104 or days[i]<"2016"<=days[i+6]:
            continue
        assert t[n-1]+6<i<=t[n]+6
        pred,beta=audit.sr.sc.forecast(x[:n],y[:n],x[j])
        if observer is not None:
            observer(days[i],x[:n],y[:n],x[j],y[j],pred)
        ref=[audit.estimate(z[:n],y[:n],z[j])[:2] for z in (x[:,1:-1],x[:,1:])]
        np.testing.assert_allclose(pred,ref,atol=1e-8,rtol=0)
        u,w=(pred[:,0]-y[j])**2
        delta=y[j]-pred[:,1]
        q=np.expm1(delta)-delta
        out["earlier" if days[i]<"2016" else "later"].append((days[i],[u,w,q[0]-q[1],beta]))
    check()
    return dict(missing=missing,**{k:summary(rows) for k,rows in out.items()})


if __name__=="__main__":
    result=run(tr.idle_check())
    path=tr.HERE/"spy_vix_result.json"
    if path.exists():
        assert json.loads(path.read_bytes())==result
    path.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print(result)
