from dollar_boundary import np,rd,tr,publish,panel_2021,usable,side
import json


def bucket(price):
    k=round(price*100)
    if abs(price*100-k)>1e-7 or k%10==0:
        return None
    return ((k+10)//20)%5,int(k%20>10)


def controls():
    for i in range(100):
        a=bucket(10+i/100)
        assert (0 if not a or a[0] else 1-2*a[1])==side(10+i/100)
        if a:
            assert 1<=abs((i-20*a[0]+50)%100-50)<=9
    assert bucket(10.011) is None


def study(data,year,check):
    days,bars,eligible,_,_=data
    assert days[-1]<'2024'
    start=min(t for t in eligible if t.startswith(str(year)))
    names=sorted(s for g in eligible[start].values() for s in g)
    n=len(days)-3-days.index(start)
    a=np.full((n,5,2,len(names)),np.nan)
    used=np.zeros(a.shape,bool)
    for j,s in enumerate(names):
        if j%40==0:
            check()
        b=bars[s]
        streak=0
        for i,t in enumerate(days[:-3]):
            streak=streak+1 if usable(b.get(t)) else 0
            if t<start or streak<252 or b[t]['c']<5:
                continue
            k=bucket(b[t]['c'])
            if k is None or sum(b[d]['c']*b[d]['v'] for d in days[i-20:i])<20e6:
                continue
            ix=(i-len(days)+3+n,*k,j)
            used[ix]=True
            r=b.get(days[i+1])
            if usable(r):
                a[ix]=(1-2*k[1])*np.clip(r['c']/r['o']-1,-.1,.1)*10000
    counts=used.sum(3)
    assert counts.min()>5
    lo=np.where(used,np.nan_to_num(a,nan=-1000),0)
    hi=np.where(used,np.nan_to_num(a,nan=1000),0)
    low,high=[(z.sum(3)/counts).sum(2) for z in (lo,hi)]
    ref=json.loads((tr.HERE/'dollar_boundary_result.json').read_text())['results'][str(year)]
    np.testing.assert_allclose([low[:,0].mean(),high[:,0].mean()],ref['day']['bp'],atol=1e-10)
    contribution=(lo[:,0]/counts[:,0,:,None]).sum((0,1))
    keep=np.argsort(contribution)[:-5]
    stripped=(lo[:,0][:,:,keep].sum(2)/used[:,0][:,:,keep].sum(2)).sum(1)
    v=low[:,0]-high[:,1:].mean(1)
    halves=[float(h.mean()) for h in np.array_split(v,2)]
    hits=0
    rng=np.random.default_rng(321)
    for _ in range(20):
        ix=((rng.integers(n,size=(1000,(n+9)//10,1))+np.arange(10))%n).reshape(1000,-1)[:,:n]
        hits+=int(sum(v[ix].mean(1)>=2*v.mean()-1e-12))
    p=min(1.,3*(1+hits)/20001)
    return dict(low=low.mean(0).tolist(),high=high.mean(0).tolist(),contrast=float(v.mean()),
                halves=halves,adjusted=p,passed=bool(min(halves)>0 and p<=.05),
                drop_stocks=float(stripped.mean()),drop_dates=float(np.sort(low[:,0])[:-5].mean()))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('requires assertions')
    controls()
    check=tr.idle_check()
    check()
    out={}
    for y,load in [(2021,lambda:panel_2021.load(check)[0]),(2022,lambda:rd.rp.load(check)[0]),(2023,lambda:rd.ac.vintage.load(check)[2])]:
        out[str(y)]=study(load(),y,check)
    check()
    publish(tr.HERE/'cent_control_result.json',dict(results=out,promotion=False))
