"""Conditional joint ranking loss. No trading interface."""
import json
import math
import numpy as np
import extreme_forecast as ef
from maximum_return import vintage,tr

COLUMNS={"base":list(range(7)),"max":list(range(8)),"count":[*range(7),8],"joint":list(range(9))}
PAIRS=(("base","max"),("base","joint"),("max","joint"),("count","joint"))


def counts(names,bars,days,i):
    x=np.asarray([[bars[s][d]["n"] for d in days[i-20:i+1]] for s in names],float)
    assert x.shape==(len(names),21) and np.isfinite(x).all() and x.min()>0
    c=np.log(x[:,-1]/x[:,:-1].mean(1))
    scalar=[math.log(v[-1]/(sum(v[:-1])/20)) for v in x]
    np.testing.assert_allclose(c,scalar,atol=1e-12)
    return ef.percentile(c)


def model(a,b):
    coef={}
    for name,idx in COLUMNS.items():
        x=a[:,idx]
        coef[name]=np.linalg.lstsq(x,b,rcond=None)[0]
        np.testing.assert_allclose(x.T@(x@coef[name]-b),0,atol=1e-8)
    return coef


def controls():
    ef.controls()
    rng=np.random.default_rng(882)
    a=rng.normal(size=(2000,9))
    a[:,0]=1
    for alpha,beta in ((0,0),(1,1),(0,1)):
        y=a[:,7]*alpha+a[:,8]*beta+rng.normal(size=len(a))
        coefs=model(a[:1000],y[:1000])
        mse={k:np.mean((a[1000:,COLUMNS[k]]@v-y[1000:])**2) for k,v in coefs.items()}
        for k,adds in (("max",beta),("count",alpha)):
            gain=mse[k]-mse["joint"]
            assert gain>.6 if adds else abs(gain)<.05
    a[:,8]=a[:,7]
    coefs=model(a,y)
    np.testing.assert_allclose(a@coefs["joint"],a[:,:8]@coefs["max"],atol=1e-9)


def score(train,cells,pairs=PAIRS):
    rows=[(x[ok]/np.sqrt(len(p)),p/np.sqrt(len(p)))
          for _,_,groups in train for x,_,_,p,ok in groups]
    coef=model(np.vstack([a for a,_ in rows]),np.concatenate([b for _,b in rows]))
    stats=[]
    for x,lo,hi,p,ok in cells:
        preds={k:x[:,COLUMNS[k]]@c for k,c in coef.items()}
        results=[]
        for a,b in pairs:
            base,aug=preds[a],preds[b]
            g,h=[(base-t)**2-(aug-t)**2 for t in (lo,hi)]
            results.append([np.minimum(g,h).mean(),np.maximum(g,h).mean(),
                            ((base[ok]-p)**2).mean(),((aug[ok]-p)**2).mean()])
        stats.append(results)
    return np.mean(stats,axis=0)


def run(check,feature=counts,feature_name='count',pairs=PAIRS):
    check()
    controls()
    old,new,full,_=vintage.load(check)
    history=ef.records(new,old[3],check,"development",feature)+ef.records(full,None,check,"q4",feature)
    groups=[[],[],[]]
    for i,(day,end,cells) in enumerate(history):
        if i%5==0:
            check()
        train=[r for r in history[:i] if vintage.mature(r[1],day)]
        if len(train)<12:
            continue
        item=score(train,cells,pairs)
        groups[int(day>="2023-10-02")].append(item)
        if day>="2023-10-02" and vintage.mature(end,full[0][-1]):
            groups[2].append(item)
    assert list(map(len,groups))==[20,12,8]
    out={}
    for j,(base,aug) in enumerate(pairs):
        a,b,c=[ef.summary(np.array(g)[:,j],k==0) for k,g in enumerate(groups)]
        if j==0:
            ref=json.loads((tr.HERE/"extreme_forecast_result.json").read_bytes())
            for r,name in zip((a,b,c),("development","q4","lag")):
                for field,value in r.items():
                    np.testing.assert_allclose(value,ref[name][field],rtol=0,atol=1e-10)
            continue
        p=min(1.,a["p"]*(len(pairs)-1))
        out[(aug+"_vs_"+base).replace("count",feature_name)]=dict(development=a,q4=b,lag=c,adjusted_p=p,
            passes=p<=.05 and a["gain_bounds"][0]>=(.01 if base=="base" else 0)
            and min(a["halves"]+[a["gain_bounds"][0],b["gain_bounds"][0],c["gain_bounds"][0]])>0)
    check()
    return out


if __name__=="__main__":
    report=run(tr.idle_check())
    path=tr.HERE/"attention_combination_result.json"
    if path.exists() and json.loads(path.read_bytes())!=report:
        raise ValueError("replay drift")
    path.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    print(report)
