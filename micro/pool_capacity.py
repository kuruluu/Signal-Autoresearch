"""Conditional simulations for future paired panel studies."""
import json
import numpy as np
import interaction_pool as pool

def sample(x,n,k,seed,check):
    rng=np.random.default_rng(seed)
    out=[]
    size=(n+k-1)//k
    sums=np.array([x[(np.arange(len(x))[:,None]+np.arange(j))%len(x)].sum(1)
                   for j in range(k+1)])
    for i in range(40):
        if i%10==0:
            check()
        start=rng.integers(len(x),size=(500,size))
        def prefix(count):
            whole,tail=divmod(count,k)
            v=sums[k][start[:,:whole]].sum(1)
            if tail:
                v+=sums[tail][start[:,whole]]
            return v
        mid=(n+1)//2
        full=prefix(n)
        first=prefix(mid)
        values=np.stack([full/n,first/mid,(full-first)/(n-mid)],axis=1)
        if i==0:
            idx=((start[:4,:,None]+np.arange(k))%len(x)).reshape(4,-1)[:,:n]
            direct=x[idx]
            expected=np.stack([direct.mean(1),direct[:,:mid].mean(1),direct[:,mid:].mean(1)],axis=1)
            np.testing.assert_allclose(values[:4],expected,atol=1e-13)
        out.append(values)
    return np.concatenate(out)

def review(x,check):
    assert x.shape==(170,4)
    x[:,1::2]-=x[:,1::2].mean(0)
    old=json.loads((pool.tr.HERE/'pool_power_result.json').read_text())
    results={}
    for n in (170,248,340,425,510,680):
        report=results[str(n)]={}
        for k in (4,8,16):
            cal=sample(x,n,k,6201,check)[:,0,1::2]
            scale=cal.std(0,ddof=1)
            cut=np.sort((cal/scale).max(1))[19000]*scale
            trial=sample(x,n,k,6202,check)
            noise=trial[:,0,1::2]
            fwer=float((noise>cut).any(1).mean())
            assert .035<fwer<.06
            row=report[str(k)]=dict(null=fwer)
            if n==170:
                from pool_power import draws
                direct=draws(x[:,1::2],k,6202,check)
                np.testing.assert_allclose(direct,noise,atol=1e-13,rtol=0)
            for shift in (.01,.015,.02):
                gain=noise+shift
                sig=(gain>cut).all(1)
                magnitude=(gain>=.01).all(1)
                halves=trial[:,1:,1::2]+shift
                stable=(np.minimum(halves,halves+trial[:,1:,::2])>0).all((1,2))
                row[str(shift)]=dict(significance=float(sig.mean()),
                    magnitude=float(magnitude.mean()),joint=float((sig&magnitude&stable).mean()))
                if n==170 and shift==.01:
                    ref=old[str(k)]['scaled2']
                    np.testing.assert_allclose(cut,ref['critical'],atol=1e-13,rtol=0)
                    boundary=(abs(gain-cut)<1e-13).any(1).mean()
                    assert ((gain>cut+1e-13).all(1).mean()<=ref['both']<=
                            (gain>cut-1e-13).all(1).mean())
                    row['boundary_fraction']=float(boundary)
                    assert abs(sig.mean()-ref['both'])<=boundary+1e-12
                    print(k,sig.mean(),ref['both'],boundary)
        print(n,[(s,round(min(v[s]['significance'] for v in report.values()),3),
                        round(min(v[s]['joint'] for v in report.values()),3)) for s in ('0.01','0.015','0.02')])
    check()
    path=pool.tr.HERE/'pool_capacity_result.json'
    if path.exists():
        assert json.loads(path.read_text())==results
    else:
        with path.open('x') as f:
            json.dump(results,f,indent=2,allow_nan=False)
            f.write('\n')

if __name__=='__main__':
    pool.run(design_review=review)
