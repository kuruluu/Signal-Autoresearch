"""Unsigned SPY risk review. No forward reads or writes."""
import csv
import json
import numpy as np
import spy_range_audit as audit
tr=audit.tr


def features(v):
    if v.shape!=(64,5) or not np.isfinite(v).all():
        raise ValueError("Need 64 complete OHLC and cash rows")
    o,h,l,c,d=v.T
    if l.min()<=0 or d.min()<0 or np.any(h<np.maximum(o,c)) or np.any(l>np.minimum(o,c)):
        raise ValueError("Invalid daily bars")
    rc,ro=[(p[1:]+d[1:])/p[:-1]-1 for p in (c,o)]
    base=audit.sr.design(63,rc,np.log(h/l)**2)
    out=np.array(base[1:-1]+[np.log(np.mean(ro[-k:]**2)) for k in (5,21,63)]+[base[-1]])
    if not np.isfinite(out).all():
        raise ValueError("Degenerate window")
    return out


def fit(x,y):
    models=[]
    for k in (7,8):
        a=np.column_stack([np.ones(len(x)),x[:,:k]])
        b=np.linalg.lstsq(a,y,rcond=None)[0]
        smear=float(np.log(np.exp(y-a@b).mean()))
        models.append(dict(intercept=float(b[0]),slopes=b[1:].tolist(),log_smear=smear))
    return json.loads(json.dumps(models,allow_nan=False))


def predict(models,x):
    result=[]
    for m in models:
        b=m["slopes"]
        z=m["intercept"]+x[:len(b)]@b
        result.append((z,z+m["log_smear"]))
    return np.array(result)


def run(check):
    check()
    days,rows=audit.build_records()
    _,_,cash=audit.sr.mh.inputs()
    with open("research/replication_first/p118_execution_inputs/SPY_1993_2023.csv") as f:
        raw=np.array([[r[k] for k in ("open","high","low","close")] for r in csv.DictReader(f)],float)
    bars=np.column_stack([raw,cash])
    x=np.array([v for _,v,_ in rows])
    y=np.array([v for _,_,v in rows])
    train=np.array([days[i+6]<"2013" for i,_,_ in rows])
    models=fit(x[train],y[train])
    scores=[]
    for j,(i,z,target) in enumerate(rows):
        if j%150==0:
            check()
        current=features(bars[i-63:i+1])
        np.testing.assert_allclose(current,z,rtol=0,atol=1e-9)
        if days[i]<"2016":
            continue
        pred=predict(models,current)
        ref=[audit.estimate(x[train,:k],y[train],x[j,:k])[:2] for k in (7,8)]
        np.testing.assert_allclose(pred,ref,rtol=0,atol=1e-9)
        loss=(target-pred[:,0])**2
        delta=target-pred[:,1]
        q=np.expm1(delta)-delta
        scores.append([*loss,q[0]-q[1],models[1]["slopes"][-1],int(days[i][:4])])
    assert len(scores)==401
    result=audit.sr.summary(scores)
    del result["adjusted_p"]
    a=np.array(scores)
    d=a[:,0]-a[:,1]
    ix=((np.random.default_rng(907).integers(401,size=(5000,51,1))+np.arange(8))%401).reshape(5000,-1)[:,:401]
    p=float((1+(d[ix].mean(1)>=2*d.mean()).sum())/5001)
    result.update(p=p,train=int(train.sum()),passes=bool(result["gain"]>=.01 and
        min(result["halves"]+[result["worst"],result["qlike"],result["beta"]])>0 and p<=.05))
    if result["passes"]:
        final=fit(x,y)
        for j in (0,len(y)//2,len(y)-1):
            np.testing.assert_allclose(predict(final,x[j]),
                [audit.estimate(x[:,:k],y,x[j,:k])[:2] for k in (7,8)],atol=1e-9,rtol=0)
        result["unsigned_review"]=dict(n=len(y),last_exit=days[rows[-1][0]+6],models=final)
    check()
    return result


if __name__=="__main__":
    result=run(tr.idle_check())
    path=tr.HERE/"spy_frozen_result.json"
    if path.exists():
        assert json.loads(path.read_bytes())==result
    path.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print({k:v for k,v in result.items() if k!="unsigned_review"})
