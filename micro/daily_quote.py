from size_direction import np,rd,tr,publish,corr,controls
import audit_stock_quote as audit
import stock_quote_transfer_source as prior


def rows(data,panel,check):
    days,bars=data[:2]
    assert days[-1]<'2024'
    out={}
    complete=[]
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
        out[day,s]=np.array(list(x)+z[:-1])
        if y is not None:
            complete.append((day[5:],list(x)+z,y))
    return out,(complete,total,eligible)


def score(data):
    rows,total,eligible=data
    dates,x,y=map(np.asarray,zip(*rows))
    x=x[:,:-1]
    test=dates>='07-01'
    days,idx=np.unique(dates[test],return_inverse=True)
    def loss(a):
        q,r=np.linalg.qr(a[~test],mode='reduced')
        beta=np.linalg.solve(r,q.T@y[~test])
        pred=a[test]@beta
        np.testing.assert_allclose(pred,a[test]@np.linalg.lstsq(a[~test],y[~test],rcond=None)[0],atol=1e-9,rtol=0)
        return np.bincount(idx,(pred-y[test])**2)/np.bincount(idx),float(beta[-1])
    base,_=loss(x[:,:6])
    full,beta=loss(x)
    diff=base-full
    m=len(days)
    starts=np.random.default_rng(935).integers(m,size=(5000,(m+9)//10,1))
    ix=((starts+np.arange(10))%m).reshape(5000,-1)[:,:m]
    p=min(1.,4*(1+int(sum(diff[ix].mean(1)>=2*diff.mean())))/5001)
    gain=float(diff.sum()/base.sum())
    halves=[float(diff[t].sum()/base[t].sum()) for t in (days<'10-01',days>='10-01')]
    cover=[eligible/total,int(test.sum())/eligible]
    return dict(dates=m,coverage=cover,train=int(sum(~test)),test=int(sum(test)),gain=gain,
                halves=halves,beta=beta,adjusted=p,passed=bool(m>=70 and min(cover)>=.8 and
                min(halves)>0 and gain>=.01 and p<=.05))



import quote_choice as choice
import size_spread
import json


def select(panel,features,pairs,year):
    cutoff=year+'-07-01'
    x,y=map(np.array,zip(*[(v,panel[k][2]) for k,v in features.items()
                          if k[0]<cutoff and panel[k][2] is not None]))
    models=[np.linalg.lstsq(x[:,:n],y,rcond=None)[0] for n in (6,10)]
    picks=[]
    for d,_,day,left,right in pairs:
        if d<cutoff or any((day,s) not in features for s in (left,right)):
            continue
        selected=[min((left,right),key=lambda s:(features[day,s][:len(b)]@b,s)) for b in models]
        picks.append((d,day,left,right,*selected))
    return picks


def study(data,year,check):
    source=choice.SOURCES[year]
    panel=audit.reconstruct(check,source)
    features,complete=rows(data,panel,check)
    ref=json.loads((tr.HERE/'size_spread_result.json').read_text())['early' if year=='2022' else 'later']
    assert size_spread.score(complete)==ref
    pairs=source.plan()['pairs']
    picks=select(panel,features,pairs,year)
    masked={k:(v[0],v[1],None if k[0]>=year+'-07-01' else v[2]) for k,v in panel.items()}
    assert picks==select(masked,features,pairs,year)
    metrics=choice.evaluate(picks,panel)
    metrics['passed']=bool(metrics['passed'])
    return dict(forecast=score(complete),choices=metrics)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('requires assertions')
    controls()
    check=tr.idle_check()
    check()
    early=study(rd.rp.load(check)[0],'2022',check)
    later=study(rd.ac.vintage.load(check)[2],'2023',check)
    check()
    publish(tr.HERE/'daily_quote_result.json',dict(early=early,later=later,promotion=False))
