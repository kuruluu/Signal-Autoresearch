from size_direction import np,rd,tr,publish,corr,controls
import audit_stock_quote as audit
import stock_quote_transfer_source as prior


def rows(data,panel,check):
    days,bars=data[:2]
    assert days[-1]<'2024'
    out=[]
    total=eligible=0
    for j,((day,s),(d,x,y)) in enumerate(sorted(panel.items())):
        if j%100==0:
            check()
        i=days.index(d)
        assert days[i+1]==day and i>=20
        test=day[5:]>='07-01'
        total+=test
        if x is None or any(t not in bars.get(s,{}) for t in days[i-20:i+1]):
            continue
        m=np.array([[bars[s][t][k] for t in days[i-20:i+1]] for k in ('o','c','v','n','h','l')],float)
        if not np.isfinite(m).all() or m.min()<=0:
            continue
        o,c,v,n,h,l=m
        r=(c/o-1)[None,:]
        z=[np.log(v).mean(),np.log(n).mean(),np.log(np.mean(np.log(h/l)**2)),
           corr(r,np.log(v)[None,:])[0],corr(r,np.log(v/n)[None,:])[0]]
        eligible+=test
        if y is not None:
            out.append((day[5:],list(x)+z,y))
    return out,total,eligible


def score(data):
    rows,total,eligible=data
    dates,x,y=map(np.asarray,zip(*rows))
    test=dates>='07-01'
    days,idx=np.unique(dates[test],return_inverse=True)
    def loss(a):
        q,r=np.linalg.qr(a[~test],mode='reduced')
        beta=np.linalg.solve(r,q.T@y[~test])
        pred=a[test]@beta
        np.testing.assert_allclose(pred,a[test]@np.linalg.lstsq(a[~test],y[~test],rcond=None)[0],atol=1e-9,rtol=0)
        return np.bincount(idx,(pred-y[test])**2)/np.bincount(idx),float(beta[-1])
    base,_=loss(x[:,:-1])
    full,beta=loss(x)
    diff=base-full
    m=len(days)
    starts=np.random.default_rng(935).integers(m,size=(5000,(m+9)//10,1))
    ix=((starts+np.arange(10))%m).reshape(5000,-1)[:,:m]
    p=min(1.,2*(1+int(sum(diff[ix].mean(1)>=2*diff.mean())))/5001)
    gain=float(diff.sum()/base.sum())
    halves=[float(diff[t].sum()/base[t].sum()) for t in (days<'10-01',days>='10-01')]
    cover=[eligible/total,int(test.sum())/eligible]
    return dict(dates=m,coverage=cover,train=int(sum(~test)),test=int(sum(test)),gain=gain,
                halves=halves,beta=beta,adjusted=p,passed=bool(m>=70 and min(cover)>=.8 and
                min(halves)>0 and gain>=.01 and p<=.05))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('requires assertions')
    controls()
    check=tr.idle_check()
    check()
    early=score(rows(rd.rp.load(check)[0],audit.reconstruct(check,prior),check))
    later=score(rows(rd.ac.vintage.load(check)[2],audit.reconstruct(check),check))
    check()
    publish(tr.HERE/'size_spread_result.json',dict(early=early,later=later,promotion=False))
