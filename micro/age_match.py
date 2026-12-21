from adjacent_quote import collect,params,patch,q,ROOT,tr,publish,json
from adjacent_score import vector,rows,np


def compare(delta):
    n=len(delta)
    starts=np.random.default_rng(935).integers(n,size=(20000,(n+3)//4,1))
    ix=((starts+np.arange(4))%n).reshape(20000,-1)[:,:n]
    p=min(1.,2*(1+int(sum(delta[ix].mean(1)>=2*delta.mean())))/20001)
    halves=[float(g.mean()) for g in np.array_split(delta,2)]
    omit=float(np.sort(delta)[:-3].mean())
    return dict(bp=float(delta.mean()),halves=halves,omit=omit,adjusted=p,
                passed=bool(n>=22 and min(halves+[omit])>0 and p<=.05))


def run():
    check=tr.idle_check()
    check()
    data,plan,blocks,audit=collect(check)
    assert audit==json.loads((tr.HERE/'adjacent_quote_result.json').read_text())
    days=data[0]
    client=q.src.Alpaca()
    root=ROOT.parent/'age_match_2021'
    pins=[]
    panel={}
    older={}
    cutoff=list(plan.values())[25][0]
    for d,(end,names) in list(plan.items())[1:]:
        check()
        old=days[days.index(end)-5]
        assert days[days.index(end)-1]==d
        args=params(old,names)
        with patch.object(q,'SYMBOLS',names),patch.object(q,'CACHE',root),patch.object(q,'params',return_value=args):
            _,pin=q.snapshot(old,client)
        pins.append(pin)
        block=json.loads((root/(old+'.json')).read_bytes())['block']
        for s in names:
            a=vector(old,block[s])
            b=vector(d,blocks[d][s])
            y=vector(end,blocks[end][s])
            if a is not None and b is not None and y is not None:
                panel[end,s]=d,b,y[2]
                older[end,s]=a
    feat,_=rows(data,panel,check)
    assert len(feat)==len(panel)
    dates,x,z,y=map(np.array,zip(*[(k[0],v,np.r_[older[k],v[6:]],panel[k][2]) for k,v in sorted(feat.items())]))
    test=dates>=cutoff
    unique,idx=np.unique(dates[test],return_inverse=True)
    def loss(a):
        q1,r=np.linalg.qr(a[~test],mode='reduced')
        coef=np.linalg.solve(r,q1.T@y[~test])
        pred=a[test]@coef
        np.testing.assert_allclose(pred,a[test]@np.linalg.lstsq(a[~test],y[~test],rcond=None)[0],atol=1e-9,rtol=0)
        e=abs(np.exp(pred)-np.exp(y[test]))
        return np.bincount(idx,e)/np.bincount(idx)
    a,b,c,d=map(loss,(z[:,:6],z,x[:,:6],x))
    check()
    publish(tr.HERE/'age_match_result.json',dict(pin=q.src.digest(''.join(pins).encode()),
        train=int(sum(~test)),test=int(sum(test)),dates=len(unique),
        old=[float(a.mean()),float(b.mean())],recent=[float(c.mean()),float(d.mean())],
        incremental=compare((a-b)-(c-d)),freshness=compare(a-c),promotion=False))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('requires assertions')
    assert compare(np.ones(25))['passed'] and not compare(-np.ones(25))['passed']
    run()
