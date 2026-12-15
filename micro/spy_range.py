"""Aggregate SPY range forecast, fixed temporal split."""
import csv
import json
import math
import numpy as np
import month_history as mh
import spy_comovement as sc
tr=mh.tr


def design(i,r,width):
    return [1.,*[np.log(np.mean(r[i-k:i]**2)) for k in (5,21,63)],
            np.prod(1+r[i-21:i])-1,np.log(width[i-4:i+1].mean())]


def summary(rows):
    a=np.array(rows)
    def gain(v):
        return float(1-v[:,1].mean()/v[:,0].mean())
    n=len(a)
    d=a[:,0]-a[:,1]
    ix=((np.random.default_rng(903).integers(n,size=(5000,(n+7)//8,1))+np.arange(8))%n).reshape(5000,-1)[:,:n]
    p=min(1.,float(2*(1+(d[ix].mean(1)>=2*d.mean()).sum())/5001))
    halves=[gain(v) for v in np.array_split(a,2)]
    worst=min(gain(a[a[:,4]!=y]) for y in np.unique(a[:,4]))
    q=float(a[:,2].mean())
    beta=float(np.median(a[:,3]))
    return dict(n=n,gain=gain(a),halves=halves,worst=worst,qlike=q,beta=beta,adjusted_p=p,
                passes=gain(a)>=.01 and min(halves+[worst,q,beta])>0 and p<=.05)


def run(check):
    check()
    sc.controls()
    days,o,cash=mh.inputs()
    path=mh.Path("research/replication_first/p118_execution_inputs/SPY_1993_2023.csv")
    raw=path.read_bytes()
    assert mh.sha256(raw).hexdigest()=="d4284f173a1c43960b8e7ab8109a529e5ce113e015baa454548247b6018c4174"
    rows=list(csv.DictReader(raw.decode().splitlines()))
    assert [r["date"] for r in rows]==days
    h,l,c=np.array([[r[k] for k in ("high","low","close")] for r in rows],float).T
    assert np.isfinite([o,h,l,c]).all() and l.min()>0
    assert np.all(l<=np.minimum(o,c)) and np.all(h>=np.maximum(o,c))
    width=np.log(h/l)**2
    rc=(c[1:]+cash[1:])/c[:-1]-1
    ro=(o[1:]+cash[1:])/o[:-1]-1
    t=np.arange(63,len(days)-6,5)
    x=np.array([design(i,rc,width) for i in t])
    y=np.array([np.log(np.mean(ro[i+1:i+6]**2)) for i in t])
    assert np.isfinite(x).all() and np.isfinite(y).all()
    results={"earlier":[],"later":[]}
    for j,i in enumerate(t):
        if j%100==0:
            check()
        assert abs(y[j]-math.log(sum(((o[k]+cash[k])/o[k-1]-1)**2 for k in range(i+2,i+7))/5))<1e-10
        if j%50==0:
            np.testing.assert_array_equal(x[j],design(i,rc[:i],width[:i+1]))
        stop=np.searchsorted(t+6,i)
        if stop<104 or days[i]<"2016"<=days[i+6]:
            continue
        assert t[stop-1]+6<i<=t[stop]+6
        pred,beta=sc.forecast(x[:stop],y[:stop],x[j])
        loss=(pred[:,0]-y[j])**2
        z=y[j]-pred[:,1]
        q=np.expm1(z)-z
        results["earlier" if days[i]<"2016" else "later"].append(
            [*loss,q[0]-q[1],beta,int(days[i][:4])])
    check()
    return {k:summary(v) for k,v in results.items()}


if __name__=="__main__":
    result=run(tr.idle_check())
    path=tr.HERE/"spy_range_result.json"
    if path.exists():
        assert json.loads(path.read_bytes())==result
    path.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print(result)
