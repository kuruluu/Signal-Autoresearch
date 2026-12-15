"""Conditional sensitivity of the original Friday screen. Offline."""
import json
import numpy as np
import friday_persistence as original

tr=original.f.tr


def design(check):
    am,pm=original.read(check)
    rows=[]
    for t,v in enumerate(am):
        valid=np.isfinite(v)
        keep=valid & np.isfinite(pm[t])
        if keep.sum()<6:
            continue
        for i in np.flatnonzero(keep):
            peers=np.delete(v,i)
            rows.append([t,i,v[i],pm[t,i],np.nanmean(peers)])
    t,i,z,y,peers=np.array(rows).T
    x=np.column_stack([np.eye(9)[i.astype(int)],t%2,peers,z])
    return t.astype(int),x,y


def evaluate(t,x,y,check):
    # One column per independent simulated panel, shared training design.
    losses=[]
    slopes=[]
    months=[]
    for m in range(12,57):
        if m%8==0:
            check()
        prior=t<2*m
        now=t//2==m
        errors=[]
        for k in (9,11,12):
            train=x[prior,:k]
            reg=np.diag([0.]*9+[np.sqrt(5.)]*(k-9))
            op=np.linalg.pinv(np.vstack([train,reg]))[:,:len(train)]
            coef=op@y[prior]
            errors.append((y[now]-np.clip(x[now,:k]@coef,0,1))**2)
        slopes.append(coef[-1])
        if len(np.unique(t[now]))==2:
            months.append(m-12)
            losses.append(np.mean([np.mean(np.array(errors)[:,t[now]%2==j],axis=1)
                                   for j in (0,1)],axis=0))
    months=np.array(months)
    loss=np.array(losses)
    idx=((np.random.default_rng(915).integers(45,size=(5000,15,1))+np.arange(3))%45).reshape(5000,45)
    counts=np.stack([np.bincount(r,minlength=45) for r in idx])[:,months]
    weights=counts/counts.sum(axis=1,keepdims=True)
    slope=np.median(slopes,axis=0)
    passed=(slope>0)&(len(months)>=36)
    out=dict(brier=loss.mean(0),slope=slope)
    for k,name in enumerate(('history','peers')):
        check()
        d=loss[:,k]-loss[:,2]
        avg=d.mean(0)
        gain=avg/loss[:,k].mean(0)
        halves=np.stack([d[months<23].mean(0),d[months>=23].mean(0)])
        p=(1+(weights@d>=2*avg).sum(0))/5001
        out[name]=dict(gain=gain,halves=halves,p=p)
        passed &= (gain>=.01)&(halves.min(0)>0)&(p<=.025)
    return out,passed


def interval(mask):
    n=len(mask)
    p=mask.mean()
    z=1.96
    center=(p+z*z/(2*n))/(1+z*z/n)
    half=z*np.sqrt(p*(1-p)/n+z*z/(4*n*n))/(1+z*z/n)
    return [float(v) for v in (p,max(0.,center-half),min(1.,center+half))]


def run(check):
    check()
    t,x,y=design(check)
    u=np.random.default_rng(916).random((len(t),512))
    z=x[:,-1]
    panels=[y[:,None]]
    report={}
    for mult in (1,3,10,30):
        prob=np.zeros(len(t))
        for j in range(9):
            take=x[:,j]==1
            odds=mult**z[take]
            lo,hi=0.,1.
            for _ in range(60):
                mid=(lo+hi)/2
                if (odds*mid/(1+odds*mid)).mean()<29/800:
                    lo=mid
                else:
                    hi=mid
            prob[take]=odds*mid/(1+odds*mid)
            assert abs(prob[take].mean()-29/800)<1e-12
        panels.append(u<prob[:,None])
        report[str(mult)]=dict(expected_after_warmup=float(prob[t>=24].sum()))
    out,passed=evaluate(t,x,np.column_stack(panels),check)
    ref=json.loads((tr.HERE/'friday_persistence_result.json').read_bytes())
    for k in ('brier','slope'):
        np.testing.assert_allclose(out[k][...,0],ref[k],rtol=0,atol=1e-11)
    for name in ('history','peers'):
        for k,v in out[name].items():
            np.testing.assert_allclose(v[...,0],ref[name][k],rtol=0,atol=1e-11)
    assert bool(passed[0])==ref['passed']
    for j,r in enumerate(report.values()):
        s=slice(1+512*j,1+512*(j+1))
        r.update(passage=interval(passed[s]),positive_peer_gain=interval(out['peers']['gain'][s]>0))
    check()
    return report


if __name__=='__main__':
    report=run(tr.idle_check())
    path=tr.HERE/'friday_power_result.json'
    if path.exists():
        assert json.loads(path.read_bytes())==report
    path.write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    print(report)
