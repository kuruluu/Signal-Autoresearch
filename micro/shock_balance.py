"""Nested sector risk models for symmetric and asymmetric extreme returns."""
import json
import numpy as np
import range_downside as rd
from range_risk import ac,feature
from extreme_forecast import percentile,intervals
tr=ac.tr


def scores(close):
    r=close[:,1:]/close[:,:-1]-1
    p=percentile(np.maximum(r.max(1),0))
    n=percentile(np.maximum(-r.min(1),0))
    return (p+n)/2,(p-n)/2


def controls():
    rng=np.random.default_rng(890)
    c=np.exp(rng.normal(size=(300,22))*.02)
    s,d=scores(c)
    assert np.allclose(s+d,percentile((c[:,1:]/c[:,:-1]-1).max(1)))
    for y in (s,s+d):
        a=np.column_stack([np.ones(len(s)),s,d])
        b=np.linalg.lstsq(a,y,rcond=None)[0]
        np.testing.assert_allclose(b,[0.,1.,float(y is not s)],atol=1e-10)
    s,d=scores(np.ones((5,22)))
    assert np.all(s==.5) and np.all(d==0)


def score(train,cells):
    rows=[(x[ok]/np.sqrt(len(p)),p/np.sqrt(len(p))) for _,_,g in train for x,_,_,p,ok in g]
    a=np.vstack([x for x,_ in rows])
    b=np.concatenate([y for _,y in rows])
    coef=[np.linalg.lstsq(a[:,:k],b,rcond=None)[0] for k in range(7,11)]
    def separate(x):
        return np.column_stack([x[:,:8],x[:,8]+x[:,9],x[:,8]-x[:,9]])
    ref=np.linalg.lstsq(separate(a),b,rcond=None)[0]
    stats=[]
    for x,lo,hi,p,ok in cells:
        pred=[x[:,:len(c)]@c for c in coef]
        np.testing.assert_allclose(pred[-1],separate(x)@ref,rtol=0,atol=1e-9)
        row=[]
        for i,j in ((0,1),(1,2),(2,3),(1,3)):
            u,v=pred[i],pred[j]
            g,h=[(u-z)**2-(v-z)**2 for z in (lo,hi)]
            row.append([np.minimum(g,h).mean(),np.maximum(g,h).mean(),
                        ((u[ok]-p)**2).mean(),((v[ok]-p)**2).mean()])
        stats.append(row)
    return np.mean(stats,axis=0)


def study(data,year,check):
    days,bars=data[:2]
    rows={}
    def observe(i,g,names,c,vol,y):
        v=np.array([[bars[s][d]["v"] for d in days[i-21:i+1]] for s in names])
        x=np.column_stack([ac.ef.design(c,v)[:,:7],feature(names,bars,days,i),*scores(c)])
        rows.setdefault(i,[]).append((x,*intervals(abs(y))))
    ref=rd.audit(data,year,check,observe)
    assert ref==json.loads((tr.HERE/"range_downside_result.json").read_bytes())[str(year)]
    history=[]
    metrics=[]
    mature=[]
    for i,cells in sorted(rows.items()):
        train=[r for r in history if ac.vintage.mature(r[1],days[i])]
        if len(train)>=12:
            if len(metrics)%5==0:
                check()
            metrics.append(score(train,cells))
            mature.append(ac.vintage.mature(days[i+6],days[-1]))
        history.append((days[i],days[i+6],cells))
    a=np.array(metrics)
    assert len(a)==32
    if year==2022:
        ref=json.loads((tr.HERE/"range_2022_result.json").read_bytes())
        np.testing.assert_allclose(ac.ef.summary(a[:,0])["gain_bounds"][0],ref["gains"][0],atol=1e-12)
    else:
        ref=json.loads((tr.HERE/"range_risk_result.json").read_bytes())["range_vs_base"]
        for key,v in (("development",a[:20,0]),("q4",a[20:,0])):
            np.testing.assert_allclose(ac.ef.summary(v)["gain_bounds"],ref[key]["gain_bounds"],atol=1e-12)
    out={}
    ix=((np.random.default_rng(890).integers(32,size=(5000,8,1))+np.arange(4))%32).reshape(5000,32)
    for j,key in enumerate(("symmetric","imbalance","both"),1):
        v=a[:,j]
        result=ac.ef.summary(v)
        gains=[float(x[:,0].mean()/x[:,2].mean()) for x in (v[:16],v[16:],v[mature])]
        p=min(1.,float(6*(1+(v[ix,0].mean(1)>=2*v[:,0].mean()).sum())/5001))
        result.update(halves=gains[:2],mature=gains[2],adjusted_p=p,
                      passes=result["gain_bounds"][0]>=.01 and min(gains)>0 and p<=.05)
        out[key]=result
    return out


def run(check):
    check()
    controls()
    early=study(rd.rp.load(check)[0],2022,check)
    late=study(ac.vintage.load(check)[2],2023,check)
    check()
    return {"2022":early,"2023":late}


if __name__=="__main__":
    report=run(tr.idle_check())
    path=tr.HERE/"shock_balance_result.json"
    if path.exists() and json.loads(path.read_bytes())!=report:
        raise ValueError("replay drift")
    path.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    for year,r in report.items():
        print(year,[(k,v["gain_bounds"],v["adjusted_p"]) for k,v in r.items()])
