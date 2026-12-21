from baseline_panel import np,rd,tr,publish,json
import panel_2021
import stock_reversal as sr


def local(a):
    d=a.sum(1).astype(float)
    i,j=np.nonzero(a)
    num=np.bincount(i,abs(d[i]-d[j]),minlength=len(d))
    den=np.bincount(i,np.hypot(d[i],d[j]),minlength=len(d))
    q=np.zeros_like(d)
    q[d>0]=1-2*num[d>0]/den[d>0]
    return d,q


def controls():
    a=np.zeros((6,6),bool)
    a[0,1:5]=a[1:5,0]=True
    d,q=local(a)
    np.testing.assert_allclose(q[:5],1-6/np.sqrt(17))
    assert q[5]==0
    assert np.all(local(~np.eye(6,dtype=bool))[1]==1)


def build(data,year,check):
    days,bars,eligible,cash,events=data
    assert days[-1]<'2024'
    if year==2023:
        dates=[]
        for first,last in [('2023-01-03','2023-09-29'),('2023-10-02','2023-12-29')]:
            dates.extend(days[days.index(first):days.index(last)-5:5])
    else:
        dates=sorted(eligible)
    assert len(dates)==(50 if year==2021 else 49)
    out=[]
    for day in dates:
        check()
        i=days.index(day)
        names=sorted(s for group in eligible[day].values() for s in group if not any(
            days[i-21]<d<=day and post<=day for d,post,_ in events.get(s,())))
        c=np.array([[bars[s][t]['c'] for t in days[i-21:i+1]] for s in names])
        w=np.array([[np.log(bars[s][t]['h']/bars[s][t]['l']) for t in days[i-20:i+1]] for s in names])
        r=np.diff(np.log(c),axis=1)
        corr=np.corrcoef(r)
        assert np.isfinite(corr).all()
        a=corr>.5
        np.fill_diagonal(a,False)
        d,q=local(a)
        for j in range(0,len(d),50):
            peers=d[a[j]]
            if len(peers):
                ref=1-2*sum(abs(d[j]-v) for v in peers)/sum((d[j]**2+v**2)**.5 for v in peers)
                assert abs(ref-q[j])<1e-10
        x=np.column_stack([np.ones(len(d)),d/(len(d)-1),d==0,np.log(r.std(1)),
                           .5*np.log((w*w).mean(1)),r.sum(1),q,np.maximum(q-.6,0)])
        assert np.isfinite(x).all()
        y=[]
        for s in names:
            row=bars[s].get(days[i+1])
            one=np.nan
            if row and row['v']>0 and not any(t==days[i+1] for t,_,_ in events.get(s,())):
                one=np.log(row['c']/bars[s][day]['c'])
            five=sr.outcome(s,days[i+1],days[i+6],bars,cash,events)[0]
            y.append([one,five])
        out.append((x,np.clip(-np.array(y,float),0,.1)))
    return out


def score(train,test,j):
    x,y=map(np.vstack,zip(*train))
    ok=np.isfinite(y[:,j])
    models=[np.linalg.lstsq(x[ok,:k],y[ok,j],rcond=None)[0] for k in (6,8)]
    stats=[]
    missing=0
    for x,y in test:
        a,b=[np.clip(x[:,:len(v)]@v,0,.1) for v in models]
        z=y[:,j]
        missing+=int(np.isnan(z).sum())
        ends=np.nan_to_num(z,nan=0),np.nan_to_num(z,nan=.1)
        base=np.array([(a-v)**2 for v in ends])
        diff=base-np.array([(b-v)**2 for v in ends])
        stats.append([base.max(0).mean(),diff.min(0).mean()])
    loss,v=np.array(stats).T
    gain=float(v.mean()/loss.mean())
    halves=[float(h.mean()) for h in np.array_split(v,2)]
    ix=((np.random.default_rng(819).integers(49,size=(20000,13,1))+np.arange(4))%49).reshape(20000,-1)[:,:49]
    p=min(1.,4*(1+int(sum(v[ix].mean(1)>=2*v.mean()-1e-15)))/20001)
    return dict(gain=gain,halves=halves,missing=missing,adjusted=p,passed=bool(gain>=.01 and min(halves)>0 and p<=.05))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('requires assertions')
    controls()
    check=tr.idle_check()
    check()
    train=build(panel_2021.load(check)[0],2021,check)
    out={}
    for year,load in [(2022,lambda:rd.rp.load(check)[0]),(2023,lambda:rd.ac.vintage.load(check)[2])]:
        test=build(load(),year,check)
        out[str(year)]={k:score(train,test,j) for j,k in enumerate(['close','five'])}
        check()
    publish(tr.HERE/'network_loss_result.json',dict(results=out,promotion=False))
