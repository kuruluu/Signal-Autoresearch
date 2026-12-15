"""Matched flag counts for sector-relative large move screening."""
import json
import numpy as np
from range_risk import ac,feature


def flags(names,x):
    k=len(names)//5
    idx=np.lexsort((names,-x))[:k]
    w=np.zeros(len(names))
    w[idx]=1/k
    return w


def bound(w,y):
    ok=np.isfinite(y)
    known=w[ok]@(abs(y[ok])>=.05)
    return [known+np.minimum(w[~ok],0).sum(),known+np.maximum(w[~ok],0).sum()]


def summary(rows,primary=False):
    a=np.array(rows)
    result=dict(n=len(a),rates=a.mean(0).tolist())
    if primary:
        n=len(a)
        ix=((np.random.default_rng(883).integers(n,size=(5000,(n+3)//4,1))
             +np.arange(4))%n).reshape(5000,-1)[:,:n]
        v=a[:,4:,0]
        p=np.minimum(1.,2*(1+(v[ix].mean(1)>=2*v.mean(0)).sum(0))/5001)
        result.update(p=p.tolist(),halves=[g.mean(0).tolist() for g in np.array_split(v,2)])
    return result


def run(check,observer=None,*,named_observer=None,design=feature,adjusted_fit=None):
    check()
    assert bound(np.array([1.,-1.,0]),np.array([np.nan,.05,np.nan]))==[-1.,0.]
    assert flags(["Z","A","B","C","D"],np.ones(5)).tolist()==[0,1,0,0,0]
    old,new,full,_=ac.vintage.load(check)
    meta={}
    def audit(day,names,y):
        meta.setdefault(day,[]).append((names,y))
    history=ac.ef.records(new,old[3],check,"development",design,audit)
    history+=ac.ef.records(full,None,check,"q4",design,audit)
    groups=[[],[],[]]
    for i,(day,end,cells) in enumerate(history):
        if i%5==0:
            check()
        train=[r for r in history[:i] if ac.vintage.mature(r[1],day)]
        if len(train)<12:
            continue
        rows=[(x[ok]/np.sqrt(len(p)),p/np.sqrt(len(p)))
              for _,_,g in train for x,_,_,p,ok in g]
        a,b=np.vstack([x for x,_ in rows]),np.concatenate([y for _,y in rows])
        if adjusted_fit is None:
            coef=ac.model(a,b)
            columns=ac.COLUMNS
        else:
            columns,coef=adjusted_fit(a,b)
        result=[]
        for (x,_,_,_,ok),(names,y) in zip(cells,meta[day],strict=True):
            assert np.array_equal(ok,np.isfinite(y))
            base,aug=[flags(names,x[:,columns[k]]@coef[k]) for k in ("base","count")]
            direct=flags(names,x[:,-1])
            if named_observer is not None:
                named_observer(day,tuple(names),y.copy(),base.copy(),direct.copy(),aug.copy())
            if observer is not None:
                observer(day,len(result),y,base,direct,aug)
            all_names=np.full(len(y),1/len(y))
            result.append([bound(w,y) for w in (all_names,base,direct,aug,aug-base,aug-direct)])
        row=np.mean(result,axis=0)
        groups[int(day>="2023-10-02")].append(row)
        if day>="2023-10-02" and ac.vintage.mature(end,full[0][-1]):
            groups[2].append(row)
    assert list(map(len,groups))==[20,12,8]
    a,b,c=[summary(g,i==0) for i,g in enumerate(groups)]
    passes=[a["rates"][4+i][0]>=.01 and a["p"][i]<=.05 and
            min(a["halves"][0][i],a["halves"][1][i],b["rates"][4+i][0],c["rates"][4+i][0])>0
            for i in range(2)]
    check()
    return dict(order=["all","controls","direct","augmented","vs_controls","vs_direct"],
                development=a,q4=b,lag=c,passes=passes)


if __name__=="__main__":
    report=run(ac.tr.idle_check())
    path=ac.tr.HERE/"range_alert_result.json"
    if path.exists() and json.loads(path.read_bytes())!=report:
        raise ValueError("replay drift")
    path.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    print(report)
