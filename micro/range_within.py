"""Fixed-effects attribution of previously viewed stock alerts."""
import json
import numpy as np
import range_downside as rd
from extreme_forecast import percentile


def project(z,w,s,g):
    a=z.copy()
    for _ in range(500):
        prev=a.copy()
        for idx in (s,g):
            mass=np.bincount(idx,w)
            for v in a.T:
                v-=(np.bincount(idx,w*v)/mass)[idx]
        if np.max(abs(a-prev))<1e-12:
            break
    else:
        raise ValueError("Projection did not converge")
    x=a[:,1:]*np.sqrt(w[:,None])
    r=a[:,0]-a[:,1:]@np.linalg.lstsq(x,a[:,0]*np.sqrt(w),rcond=None)[0]
    q=w*r/(w@(r*r))
    for idx in (s,g):
        assert np.max(abs(np.bincount(idx,q)))<1e-9
    np.testing.assert_allclose(q@z,[1,0,0],atol=1e-9)
    return q


def controls():
    rng=np.random.default_rng(898)
    s,g=np.indices((12,9)).reshape(2,-1)
    mask=(s+g)%5!=0
    s,g=s[mask],g[mask]
    w=1/np.bincount(g)[g]
    z=rng.normal(size=(len(w),3))
    q=project(z,w,s,g)
    x=np.column_stack([z,np.eye(12)[s],np.eye(9)[g]])
    for b in (0,.03):
        y=b*z[:,0]+z[:,1]+np.sin(s)+np.cos(g)
        ref=np.linalg.lstsq(x*np.sqrt(w[:,None]),y*np.sqrt(w),rcond=None)[0][0]
        np.testing.assert_allclose([q@y,ref],b,atol=1e-10)


def study(data,year,check):
    days,bars=data[:2]
    cells=[]
    def observe(i,g,names,c,vol,y):
        width=rd.feature(names,bars,days,i)
        k=len(names)//5
        a=rd.flags(names,width)*k
        v=rd.flags(names,vol)*k
        cells.append((i,names,np.column_stack([a,percentile(vol),v]),y))
    parent=rd.audit(data,year,check,observe)
    assert parent==json.loads((rd.tr.HERE/"range_downside_result.json").read_bytes())[str(year)]
    check()
    sizes=np.array([len(r[1]) for r in cells])
    g=np.repeat(np.arange(len(cells)),sizes)
    _,d=np.unique(np.repeat([r[0] for r in cells],sizes),return_inverse=True)
    assert np.all(np.bincount(d[np.cumsum(sizes)-1])==11) and len(cells)==539
    _,s=np.unique([name for row in cells for name in row[1]],return_inverse=True)
    w=1/sizes[g]
    z=np.vstack([r[2] for r in cells])
    y=np.concatenate([r[3] for r in cells])
    ok=np.isfinite(y)
    hit=abs(y)>=.05
    q=project(z,w,s,g)
    def bounds(a):
        return [np.where(ok,a*hit,op(a,0)) for op in (np.minimum,np.maximum)]
    lo,hi=bounds(q)
    a=z[:,0]>.5
    n=np.bincount(g,a.astype(float))[g]
    raw=(a/n-(~a)/(sizes[g]-n))/len(cells)
    freq=np.bincount(s,a.astype(float))
    switch=(freq>0)&(freq<np.bincount(s))
    daily=np.bincount(d,lo)*49
    halves=[float(x.mean()) for x in np.array_split(daily,2)]
    worst=float(lo.sum()-max(0.,np.bincount(s,lo).max()))
    ix=((np.random.default_rng(898).integers(49,size=(5000,13,1))+np.arange(4))%49).reshape(5000,-1)[:,:49]
    p=min(1.,float(2*(1+(daily[ix].mean(1)>=2*daily.mean()).sum())/5001))
    check()
    return dict(symbols=len(freq),switch_fraction=float(switch.mean()),unknown=int((~ok).sum()),
                raw=[float(x.sum()) for x in bounds(raw)],within=[float(lo.sum()),float(hi.sum())],
                halves=halves,worst=worst,adjusted_p=p,
                passes=bool(lo.sum()>=.01 and min(halves+[worst])>0 and p<=.05))


if __name__=="__main__":
    check=rd.tr.idle_check()
    check()
    controls()
    result={"2022":study(rd.rp.load(check)[0],2022,check),
            "2023":study(rd.ac.vintage.load(check)[2],2023,check)}
    path=rd.tr.HERE/"range_within_result.json"
    if path.exists():
        assert json.loads(path.read_bytes())==result
    path.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print(result)
