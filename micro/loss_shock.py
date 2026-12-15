"""Incremental adverse-extreme forecast with direct historical loss controls."""
import json
import numpy as np
from shock_balance import ac,rd,tr,feature,percentile,intervals


def fit(x,y):
    out=[]
    for a in (x[:,:-1],x):
        q,r=np.linalg.qr(a,mode="reduced")
        beta=np.linalg.solve(r,q.T@y)
        np.testing.assert_allclose(beta,np.linalg.lstsq(a,y,rcond=None)[0],atol=1e-10,rtol=0)
        out.append(beta)
    return out


def controls():
    rng=np.random.default_rng(895)
    x=rng.normal(size=(3000,10))
    x[:,0]=1
    for k in (0,1):
        y=x[:,1]+k*x[:,-1]+rng.normal(size=len(x))
        u,v=[np.mean((x[1500:,:len(b)]@b-y[1500:])**2) for b in fit(x[:1500],y[:1500])]
        assert (v<u*.7 if k else abs(v/u-1)<.01)


def study(data,year,check,*,alternative=None,seed=895,positive=True):
    days,bars=data[:2]
    rows={}
    def observe(i,g,names,c,vol,y):
        volume=np.array([[bars[s][d]["v"] for d in days[i-21:i+1]] for s in names])
        if alternative is not None:
            x,target=alternative(names,bars,days,i,c,volume,y)
            rows.setdefault(i,[]).append((x,*intervals(target)))
            return
        w=c[:,1::5]
        prior=np.maximum(1-w[:,1:]/w[:,:-1],0).mean(1)
        shock=np.maximum(1-c[:,1:]/c[:,:-1],0).max(1)
        x=np.column_stack([ac.ef.design(c,volume)[:,:7],feature(names,bars,days,i),
                           percentile(prior),percentile(shock)])
        rows.setdefault(i,[]).append((x,*intervals(np.maximum(-y,0))))
    ref=rd.audit(data,year,check,observe)
    assert ref==json.loads((tr.HERE/"range_downside_result.json").read_bytes())[str(year)]
    hist,stats,mature,coef=[],[],[],[]
    unknown=0
    for i,cells in sorted(rows.items()):
        train=[group for end,group in hist if ac.vintage.mature(end,days[i])]
        if len(train)>=12:
            if len(stats)%5==0:
                check()
            sample=[(x[ok]/np.sqrt(len(p)),p/np.sqrt(len(p))) for group in train for x,_,_,p,ok in group]
            a,b=fit(np.vstack([x for x,_ in sample]),np.concatenate([p for _,p in sample]))
            coef.append(b[-1])
            scores=[]
            for x,lo,hi,p,ok in cells:
                u,v=x[:,:-1]@a,x@b
                g,h=[(u-z)**2-(v-z)**2 for z in (lo,hi)]
                unknown+=int((~ok).sum())
                scores.append([np.minimum(g,h).mean(),np.maximum(g,h).mean(),
                               ((u[ok]-p)**2).mean(),((v[ok]-p)**2).mean()])
            stats.append(np.mean(scores,axis=0))
            mature.append(ac.vintage.mature(days[i+6],days[-1]))
        hist.append((days[i+6],cells))
    z=np.array(stats)
    assert z.shape==(32,4)
    out=ac.ef.summary(z)
    gains=[float(t[:,0].mean()/t[:,2].mean()) for t in (z[:16],z[16:],z[mature])]
    ix=((np.random.default_rng(seed).integers(32,size=(5000,8,1))+np.arange(4))%32).reshape(5000,32)
    p=min(1.,float(2*(1+(z[ix,0].mean(1)>=2*z[:,0].mean()).sum())/5001))
    out.update(unknown=unknown,halves=gains[:2],mature=gains[2],adjusted_p=p,
               median_beta=float(np.median(coef)),passes=bool(out["gain_bounds"][0]>=.01 and
               min(gains)>0 and (not positive or np.median(coef)>0) and p<=.05))
    return out


if __name__=="__main__":
    check=tr.idle_check()
    check()
    controls()
    result={"2022":study(rd.rp.load(check)[0],2022,check),
            "2023":study(ac.vintage.load(check)[2],2023,check)}
    check()
    path=tr.HERE/"loss_shock_result.json"
    if path.exists():
        assert json.loads(path.read_bytes())==result
    path.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print(result)
