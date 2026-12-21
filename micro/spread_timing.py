from daily_quote import np,rd,tr,publish,audit,prior,rows,score,json
from collections import defaultdict


def stats(days,errors):
    dates,ix=np.unique(days,return_inverse=True)
    loss=np.array([np.bincount(ix,z*z)/np.bincount(ix) for z in errors])
    delta=loss[0]-loss[1]
    n=len(dates)
    starts=np.random.default_rng(935).integers(n,size=(5000,(n+9)//10,1))
    draw=((starts+np.arange(10))%n).reshape(5000,-1)[:,:n]
    p=min(1.,4*(1+int(sum(delta[draw].mean(1)>=2*delta.mean())))/5001)
    gain=float(delta.mean()/loss[0].mean())
    halves=[float(delta[m].mean()/loss[0,m].mean()) for m in (dates<'10-01',dates>='10-01')]
    return dict(n=len(days),dates=n,gain=gain,halves=halves,adjusted=p,
                passed=bool(n>=70 and gain>=.01 and min(halves)>0 and p<=.05))


def fit(x,y,test,groups):
    centered=np.column_stack([x,y])
    for s in np.unique(groups):
        m=groups==s
        assert sum(m&~test)>=2
        centered[m]-=centered[m&~test].mean(0)
    def error(a,b):
        coef=np.linalg.lstsq(a[~test],b[~test],rcond=None)[0]
        q,r=np.linalg.qr(a[~test],mode='reduced')
        np.testing.assert_allclose(coef,np.linalg.solve(r,q.T@b[~test]),atol=1e-8)
        return b[test]-a[test]@coef
    return [error(x[:,:k],y) for k in (6,10)], [error(centered[:,1:k],centered[:,-1]) for k in (6,10)]


def controls():
    rng=np.random.default_rng(935)
    x=rng.normal(size=(500,10))
    x[:,0]=1
    s=np.arange(500)%20
    t=np.arange(500)>=300
    y=s+x[:,1]+x[:,9]
    _,(a,b)=fit(x,y,t,s)
    assert max(abs(b))<1e-9 and a.std()>.5
    _,(a,b)=fit(x,y+4*s,t,s)
    assert max(abs(b))<1e-9


def study(data,source,key,check):
    panel=audit.reconstruct(check,source)
    features,complete=rows(data,panel,check)
    ref=json.loads((tr.HERE/'daily_quote_result.json').read_text())[key]['forecast']
    assert score(complete)==ref
    counts=defaultdict(int)
    valid=[]
    for (day,s),x in sorted(features.items()):
        y=panel[day,s][2]
        if y is not None:
            counts[s]+=int(day[5:]<'07-01')
            valid.append((day[5:],s,x,y))
    d,s,x,y=map(np.array,zip(*(r for r in valid if counts[r[1]]>=2)))
    t=d>='07-01'
    pooled,fixed=fit(x,y,t,s)
    d,s=d[t],s[t]
    last={}
    pairs=[]
    for i,name in enumerate(s):
        if name in last:
            pairs.append((last[name],i))
        last[name]=i
    a,b=np.array(pairs).T
    _,ix,num=np.unique(d,return_inverse=True,return_counts=True)
    w=1/num[ix]/len(num)
    components=[]
    for e in pooled:
        means=np.zeros_like(e)
        for name in last:
            m=s==name
            means[m]=np.average(e[m],weights=w[m])
        parts=[float(w@((e-means)**2)),float(w@(means**2))]
        assert abs(sum(parts)-w@(e**2))<1e-10
        components.append(parts)
    return dict(stocks=len(last),coverage=len(d)/ref['test'],components=components,
                pooled=stats(d,pooled),fixed=stats(d,fixed),
                changes=stats(d[b],[e[b]-e[a] for e in fixed]))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('requires assertions')
    controls()
    check=tr.idle_check()
    check()
    early=study(rd.rp.load(check)[0],prior,'early',check)
    later=study(rd.ac.vintage.load(check)[2],audit.src,'later',check)
    check()
    publish(tr.HERE/'spread_timing_result.json',dict(early=early,later=later,promotion=False))
