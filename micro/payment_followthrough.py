"""Offline second-week relative return forecast. No order interface."""
from collections import Counter
import json
from datetime import date,timedelta
import numpy as np
import dividend_payment as pay
import dividend_transfer as transfer
tr=pay.tr


def features(days,j,s,bars,structural):
    window=days[j-24:j+1]
    if any(window[0]<=d<=days[j] and posted<=days[j] for d,posted,_ in structural.get(s,())):
        return None
    rows=[bars[s].get(t,{}) for t in window]
    a=np.array([[r.get(k,np.nan) for k in ('c','v','n')] for r in rows],float)
    if not np.isfinite(a).all() or a.min()<=0:
        return None
    c,v,n=a.T
    if c[-1]<5 or np.mean(c[-21:-1]*v[-21:-1])<1e6:
        return None
    return np.array([c[-1]/c[-6]-1,(c[-20:]/c[-21:-1]-1).std(),
                     np.log(v[:-5].mean()),np.log(n[:-5].mean()),
                     np.log(v[-5:].mean()/v[:-5].mean()),np.log(n[-5:].mean()/n[:-5].mean())])


def sample(year,check):
    if year=='2022':
        days,bars,eligible,structural,roster,events=transfer.population(check)
        cash=transfer.rp.load(check)[0][3]
    else:
        days,bars,eligible,cash,structural,roster,events=pay.population(check)
    assert days[-1].startswith(year)
    slots=[j for j in range(len(days)-6) if days[j].startswith(year)]
    counts=Counter()
    selected=[]
    for i,s,peers in pay.matched(days,bars,eligible,roster,events,check):
        counts['anchors']+=1
        if i+11>=len(days):
            counts['year_end']+=1
            continue
        j=i+5
        signals={u:features(days,j,u,bars,structural) for u in [s]+peers}
        for rank,(a,b) in enumerate([(s,p) for p in peers]+[(peers[0],peers[1])],1):
            if signals[a] is None or signals[b] is None:
                counts['ineligible' if rank<=3 else 'placebo_ineligible']+=1
                continue
            selected.append((j,a,b,rank,signals[a]-signals[b]))
    assert counts['anchors']=={'2022':1426,'2023':1456}[year]
    rows=[]
    for idx,(j,a,b,rank,x) in enumerate(selected):
        if idx%200==0:
            check()
        def outcome(u):
            d,e=days[j+1],days[j+6]
            value=pay.q.sr.outcome(u,d,e,bars,cash,structural)[0]
            if value is not None:
                start=bars[u][d]['o']
                payout=sum(cash.get(u,{}).get(t,0) for t in days[j+2:j+7])
                assert abs(value-(bars[u][e]['o']-start+payout)/start)<1e-10
            return value
        u,v=outcome(a),outcome(b)
        if u is None or v is None:
            counts['missing' if rank<=3 else 'placebo_missing']+=1
            continue
        rows.append([j-slots[0],rank,*x,u-v])
    arr=np.asarray(rows)
    counts['observed']=int(sum(arr[:,1]<=3))
    counts['placebo']=len(arr)-counts['observed']
    return arr,[days[j] for j in slots],dict(counts)


def fit(x,y):
    b=np.linalg.lstsq(x,y,rcond=None)[0]
    q,r=np.linalg.qr(x,mode='reduced')
    np.testing.assert_allclose(b,np.linalg.solve(r,q.T@y),atol=1e-10)
    return b


def evaluate(train,test,dates,coverage,feature):
    def design(a):
        return np.column_stack((np.ones(len(a)),a[:,2:6],a[:,feature]))
    train=train[train[:,1]<=3]
    X=design(train)
    b=fit(X[:,:-1],train[:,-1])
    c=fit(X,train[:,-1])
    Z=design(test)
    y=test[:,-1]
    loss=np.column_stack((y,y-Z[:,:-1]@b,y-Z@c))
    def daily(mask):
        idx=test[mask,0].astype(int)
        n=np.bincount(idx,minlength=len(dates))
        l=loss[mask]
        a=np.column_stack((l*l,abs(l[:,1:])))
        sums=np.zeros((len(dates),5))
        np.add.at(sums,idx,a)
        return sums/np.maximum(n[:,None],1),n>0
    def gain(a):
        return float(1-a[:,2].sum()/a[:,1].sum()) if a[:,1].sum() else 0.
    ranks=test[:,1]
    a,active=daily(ranks<=3)
    g=gain(a)
    early=np.array([d[5:7]<'07' for d in dates])
    halves=[gain(a[early]),gain(a[~early])]
    delta=a[:,1]-a[:,2]
    n=len(delta)
    starts=np.random.default_rng(947).integers(n,size=(5000,(n+19)//20,1))
    ix=((starts+np.arange(20))%n).reshape(5000,-1)[:,:n]
    p=min(1.,2*(1+int((delta[ix].mean(1)>=2*delta.mean()).sum()))/5001)
    mae=float(1-a[:,4].sum()/a[:,3].sum())
    zero=float(1-a[:,2].sum()/a[:,0].sum())
    return dict(gain=g,dates=int(active.sum()),coverage=coverage,halves=halves,adjusted_p=p,
                slope=float(c[-1]),mae_gain=mae,vs_zero=zero,
                first=gain(daily(ranks==1)[0]),others=gain(daily((ranks==2)|(ranks==3))[0]),
                placebo=gain(daily(ranks==4)[0]),
                passed=bool(active.sum()>=150 and coverage>=.98 and g>=.005 and
                            min(halves)>0 and p<=.05 and mae>0 and zero>0))


def controls():
    rng=np.random.default_rng(947)
    dates=[str(date(2023,1,1)+timedelta(days=i)) for i in range(240)]
    a=np.column_stack((np.repeat(np.arange(240),10),np.ones(2400),rng.normal(size=(2400,7))))
    b=a.copy()
    b[:,2:]=rng.normal(size=(2400,7))
    for col in (6,7):
        null=evaluate(a,b,dates,1.,col)
        assert not null['passed']
        x,y=a.copy(),b.copy()
        for arr in (x,y):
            arr[:,-1]+=arr[:,col]
        m=evaluate(x,y,dates,1.,col)
        assert m['passed']
        y[:,-1]*=-1
        assert evaluate(x,y,dates,1.,col)['slope']==m['slope']
    bars={'s':{i:dict(c=10,v=200000,n=100) for i in range(40)}}
    before=features(list(range(40)),25,'s',bars,{})
    bars['s'][26]['v']*=100
    np.testing.assert_array_equal(before,features(list(range(40)),25,'s',bars,{}))
    assert features(list(range(40)),25,'s',bars,{'s':[(24,25,'split')]}) is None


if __name__=='__main__':
    check=tr.idle_check()
    check()
    controls()
    check()
    train,_,a=sample('2022',check)
    test,dates,b=sample('2023',check)
    coverage=min(row['observed']/(row['observed']+row.get('missing',0)) for row in (a,b))
    results={'2022':a,'2023':b}
    for name,col in [('shares',6),('transactions',7)]:
        check()
        results[name]=evaluate(train,test,dates,coverage,col)
    print(json.dumps(results,allow_nan=False,indent=2))
