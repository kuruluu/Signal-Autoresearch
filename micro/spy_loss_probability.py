"""Forecast a fixed SPY loss event using past standardized forecast errors."""
import json
import math
import numpy as np
import spy_range_audit as audit
tr=audit.tr


def probability(past,scale):
    return ((past<=-.02/scale).sum(0)+.5)/(len(past)+1)


def predict(t,scale,r):
    z=r[:,None]/scale
    output=[]
    for j,i in enumerate(t):
        n=np.searchsorted(t+6,i)
        if n<104:
            continue
        assert t[n-1]+6<i<=t[n]+6
        p=probability(z[:n],scale[j])
        if j%50==0:
            for k in range(2):
                hits=sum(r[h]/scale[h,k]<=-.02/scale[j,k] for h in range(n))
                assert p[k]==(hits+.5)/(1+n)
        prior=((r[:n]<=-.02).sum()+.5)/(n+1)
        output.append((j,*p,prior))
    return output


def controls():
    z=np.array([[-2.,-1.],[-1.,0.],[0.,1.]])
    np.testing.assert_allclose(probability(z,np.array([.02,.01])),[.625,.125])
    rng=np.random.default_rng(904)
    t=np.arange(160)*5
    s=rng.uniform(.01,.04,size=(160,2))
    r=rng.normal(0,.02,160)
    before=predict(t,s,r)
    s[131:]*=2
    r[130:]=-1
    assert [a for a in before if a[0]<=130]==[a for a in predict(t,s,r) if a[0]<=130]


def assess(rows):
    a=np.array(rows)
    n=len(a)
    loss=(a[:,:3]-a[:,3:4])**2
    d=loss[:,0]-loss[:,1]
    gain=d.mean()/loss[:,0].mean()
    ix=((np.random.default_rng(904).integers(n,size=(5000,(n+7)//8,1))+np.arange(8))%n).reshape(5000,-1)[:,:n]
    p=min(1.,float(2*(1+(d[ix].mean(1)>=2*d.mean()).sum())/5001))
    halves=[float(x.mean()) for x in np.array_split(d,2)]
    worst=min(float(d[a[:,4]!=yr].mean()) for yr in np.unique(a[:,4]))
    high=[]
    for k in (0,1):
        mask=a[:,k]>=.10
        high.append([int(mask.sum()),float(a[mask,k].mean()),float(a[mask,3].mean())] if mask.any() else [0,None,None])
    cap=a[:,5]>0
    other=float((loss[:,2]-loss[:,1]).mean())
    return dict(n=n,events=int(a[:,3].sum()),scores=loss.mean(0).tolist(),high=high,
                gain=float(gain),halves=halves,worst=worst,adjusted_p=p,
                capped_n=int(cap.sum()),contributions=[float(d[m].sum()/n) for m in (cap,~cap)],
                passes=bool(gain>=.01 and min(halves+[worst,other])>0 and p<=.05))


def run(check):
    check()
    controls()
    forecasts={}
    def observe(i,k,lv):
        pair=forecasts.setdefault(i,[])
        assert k==len(pair)
        pair.append(math.sqrt(5*math.exp(lv)))
    parent=audit.run(check,observe)
    assert parent==json.loads((tr.HERE/"spy_range_audit_result.json").read_bytes())
    days,o,div=audit.sr.mh.inputs()
    t=np.array(sorted(forecasts))
    s=np.array([forecasts[i] for i in t])
    assert np.isfinite(s).all() and s.min()>0
    r=np.array([(o[i+6]+sum(div[i+2:i+7]))/o[i+1]-1 for i in t])
    groups={"earlier":[],"later":[]}
    for j,p,q,b in predict(t,s,r):
        year=int(days[t[j]][:4])
        groups["earlier" if year<2016 else "later"].append(
            [p,q,b,r[j]<=-.02,year,max(s[j])*math.sqrt(252/5)<=.15])
    check()
    return {key:assess(rows) for key,rows in groups.items()}


if __name__=="__main__":
    result=run(tr.idle_check())
    path=tr.HERE/"spy_loss_probability_result.json"
    if path.exists():
        assert json.loads(path.read_bytes())==result
    path.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print(result)
