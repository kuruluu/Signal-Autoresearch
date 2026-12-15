"""Frozen alert decomposition across sectors, market stress and direction."""
import json
import hashlib
import numpy as np
import engine
import range_alert as alert

tr=alert.ac.tr


def stress():
    raw=engine.SOURCE.read_bytes()
    assert hashlib.sha256(raw).hexdigest()==engine.DIGEST
    data=json.loads(raw)
    days=sorted(d for d in data["opens"] if "2017"<=d<"2024")
    price=np.array([data["opens"][d] for d in days])
    cash=np.array([data["dividends"].get(d,0.) for d in days])
    r=(price[1:]+cash[1:])/price[:-1]-1
    rms=np.sqrt(np.mean(np.lib.stride_tricks.sliding_window_view(r,20)**2,axis=1))
    result={}
    for j in range(252,len(rms)):
        i=j+20
        assert abs(rms[j]-np.linalg.norm(r[i-20:i])/np.sqrt(20))<1e-12
        result[days[i]]=bool(rms[j]>np.median(rms[j-252:j]))
    return result


def event(y,weights):
    w=np.array(weights)
    assert np.all(w[:,~np.isfinite(y)]==0)
    result=w@np.column_stack([y>=.05,y<=-.05])
    np.testing.assert_allclose(result.sum(1),w@(abs(y)>=.05))
    return result


def run(check):
    test=event(np.array([.05,-.05,np.nan]),[[1,0,0],[0,1,0]])
    np.testing.assert_array_equal(test,np.eye(2))
    flags=stress()
    rows={}
    def observe(day,index,y,*weights):
        cells=rows.setdefault(day,[])
        assert len(cells)==index
        cells.append(event(y,weights))
    previous=alert.run(check,observe)
    assert previous==json.loads((tr.HERE/"range_alert_result.json").read_bytes())
    result={}
    for label in ("development","q4"):
        dates=sorted(d for d in rows if (d<"2023-10-02")==(label=="development"))
        high=np.array([flags[d] for d in dates])
        a=np.array([rows[d] for d in dates])
        n=len(dates)
        assert a.shape==(n,11,3,2)
        np.testing.assert_allclose(a.mean((0,1)).sum(1),np.array(previous[label]["rates"])[1:4,0])
        out=dict(quiet=int((~high).sum()),stress=int(high.sum()),precision_by_side=a.mean((0,1)).tolist())
        for j,name in enumerate(("direct","augmented"),1):
            diff=a[:,:,j]-a[:,:,0]
            v=diff.mean(1)
            omitted=[float(np.delete(diff,g,axis=1).sum(2).mean()) for g in range(11)]
            split=[float(v[mask].sum(1).mean()) if mask.any() else None for mask in (~high,high)]
            r=dict(omission=[min(omitted),max(omitted)],regime=split,by_side=v.mean(0).tolist())
            if label=="development":
                ix=((np.random.default_rng(884).integers(n,size=(5000,5,1))+np.arange(4))%n).reshape(5000,n)
                r["halves"]=[g.mean(0).tolist() for g in np.array_split(v,2)]
                r["adjusted_p"]=np.minimum(1.,4*(1+(v[ix].mean(1)>=2*v.mean(0)).sum(0))/5001).tolist()
            out[name]=r
        result[label]=out
    for name in ("direct","augmented"):
        a,b=[result[k][name] for k in ("development","q4")]
        result[name]=dict(sector=min(a["omission"]+b["omission"])>0,
            regime=all(min(r["quiet"],r["stress"])>=4 for r in result.values() if "quiet" in r)
                   and min(a["regime"]+b["regime"])>0,
            direction=[a["adjusted_p"][i]<=.05 and min(g[i] for g in a["halves"]+[b["by_side"]])>0
                       for i in (0,1)])
    check()
    return result


if __name__=="__main__":
    report=run(tr.idle_check())
    path=tr.HERE/"range_robustness_result.json"
    if path.exists() and json.loads(path.read_bytes())!=report:
        raise ValueError("replay drift")
    path.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    print(report)
