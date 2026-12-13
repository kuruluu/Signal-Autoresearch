"""Fixed, walk-forward ETF half-spread forecast. No execution claims."""
import os
for k in ("OPENBLAS_NUM_THREADS","MKL_NUM_THREADS","NUMEXPR_NUM_THREADS","OMP_NUM_THREADS"):
    os.environ[k]="1"
from collections import Counter
import json
from pathlib import Path
import statistics
import math
import numpy as np
import panel
import block_sign
import quote_source as source
import stock_source as src

HERE=Path(__file__).resolve().parent
PLAN="aed6301b757e1d288287bd643266ed45e08db948aa94dba7dde90368c3345d0f"


def data():
    if src.digest((HERE/"LIQUIDITY_V1.md").read_bytes().replace(b"\r\n",b"\n"))!=PLAN:
        raise ValueError("plan drift")
    p,days,o,c,events,x,div,spy=panel.panel()
    if list(p.SYMBOLS)!=source.SYMBOLS:
        raise ValueError("asset order")
    dates=[]
    costs=[]
    signals=[]
    reasons=Counter()
    ages=[]
    conditions=Counter()
    hashes=[]
    gaps={}
    for day in source.schedule():
        snap,h=source.snapshot(day)
        hashes.append(h)
        missing=[]
        for s in source.SYMBOLS:
            reason,r=snap[s]
            reasons[reason]+=1
            if reason!="ok":
                missing.append([s,reason])
            else:
                ages.append(r["age_ns"]/1e9)
                conditions.update(r["conditions"] or ["unreported"])
        if missing:
            gaps[day]=missing
            continue
        dates.append(day)
        costs.append([snap[s][1]["cost"] for s in source.SYMBOLS])
        i=days.index(day)-1
        ret=c[i-19:i+1]/c[i-20:i]-1
        volatility=ret.std(0)
        dollar=x["dollar"]
        relative=dollar[i]/dollar[i-20:i].mean(0)
        signals.append(np.stack([np.log(volatility),np.log(relative)],axis=1))
    log=source.CACHE/"rejections.json"
    if log.exists():
        if json.loads(log.read_text())!=gaps:
            raise ValueError("coverage drift")
    else:
        src.store(log,json.dumps(gaps,sort_keys=True).encode())
    coverage=dict(days=len(hashes),complete=len(dates),quote_status=dict(reasons),
        age_seconds_p50_p95_max=np.quantile(ages,[.5,.95,1]).tolist(),
        conditions=dict(conditions),digest=src.digest(json.dumps(hashes).encode()))
    return dates,np.array(costs),np.array(signals),coverage


def predictions(y,x):
    if len(y)<=32 or not np.isfinite(x).all() or not np.isfinite(y).all() or np.any(y<=0):
        raise ValueError("insufficient or invalid history")
    med=np.array([np.median(y[i-12:i],axis=0) for i in range(12,len(y))])
    result=[]
    for i in range(32,len(y)):
        train=x[12:i].reshape(-1,2)
        center=train.mean(0)
        scale=train.std(0)
        if min(scale)<=0:
            raise ValueError("constant training feature")
        z=(train-center)/scale
        target=np.log(y[12:i]/med[:i-12]).ravel()
        test=(x[i]-center)/scale
        base=med[i-12]
        row=[base]
        for n in (1,2):
            a=z[:,:n]
            w=np.linalg.solve(a.T@a+25*np.eye(n),a.T@target)
            row.append(base*np.exp((test[:,:n]@w).clip(-math.log(2),math.log(2))))
        result.append(np.stack(row,axis=1))
    return np.array(result)


def independent(y,x):
    # Scalar, explicit 2x2 normal equations and separately indexed medians.
    result=[]
    hist=[]
    for i in range(12,len(y)):
        ref=[statistics.median(y[j][k] for j in range(i-12,i)) for k in range(9)]
        if i>=32:
            u,v,r=zip(*hist)
            mu,mv=statistics.mean(u),statistics.mean(v)
            su,sv=statistics.pstdev(u),statistics.pstdev(v)
            a=[(k-mu)/su for k in u]
            b=[(k-mv)/sv for k in v]
            def dot(s,t):
                return math.fsum(m*n for m,n in zip(s,t))
            aa,bb,ab=dot(a,a)+25,dot(b,b)+25,dot(a,b)
            ar,br=dot(a,r),dot(b,r)
            det=aa*bb-ab*ab
            wa,wb=(ar*bb-br*ab)/det,(br*aa-ar*ab)/det
            row=[]
            for k,(m,n) in enumerate(x[i]):
                h,j=(m-mu)/su,(n-mv)/sv
                row.append([ref[k]*min(2,max(.5,math.exp(t))) for t in (0,h*ar/aa,h*wa+j*wb)])
            result.append(row)
        hist.extend((*x[i][k],math.log(y[i][k]/ref[k])) for k in range(9))
    return np.array(result)


def assess(y,forecast):
    loss=np.abs(y[32:,:,None]-forecast)
    gains=loss[:,:,:2]-loss[:,:,2:]
    paths=gains.mean(1)
    halves=np.array([q.mean(0) for q in np.array_split(paths,2)])
    blocks=np.add.reduceat(paths,np.arange(0,len(paths),4),axis=0)
    signs=np.random.default_rng(93501).choice([-1.,1.],size=(9999,len(blocks)))
    p=block_sign.pvalues(blocks,signs)
    return dict(mae=loss.mean((0,1)).tolist(),gain=paths.mean(0).tolist(),
        halves=halves.tolist(),adjusted_p=p.tolist(),
        passes=bool(paths[:,0].mean()>=.05 and halves.min()>0 and p.max()<=.05),
        leave_one_out=[np.delete(gains,k,axis=1).mean((0,1)).tolist() for k in range(9)],
        expensive_quartile_mae=loss[y[32:]>=np.quantile(y[32:],.75)].mean(0).tolist())


def run():
    dates,y,x,coverage=data()
    if len(dates)<max(33,.8*coverage["days"]):
        return dict(plan=PLAN,coverage=coverage,status="inconclusive, coverage")
    f=predictions(y,x)
    np.testing.assert_allclose(f,independent(y.tolist(),x.tolist()),rtol=1e-10,atol=1e-12)
    result=assess(y,f)
    loss=abs(y[32:,:,None]-f)
    years=sorted(set(day[:4] for day in dates[32:]))
    return dict(plan=PLAN,prices=panel.BARS,coverage=coverage,dates=len(f),first=dates[32],last=dates[-1],
        order=["median","volatility","volatility_and_volume"],unit="half-spread bp",
        annual_mae={year:loss[[d[:4]==year for d in dates[32:]]].mean((0,1)).tolist() for year in years},
        independent_replay=True,status="exploratory quote proxy",**result)
