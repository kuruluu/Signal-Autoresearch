"""Transaction and share-volume identity on frozen matched pairs."""
import json
import numpy as np
import dividend_transfer as transfer
tr=transfer.tr


def changes(a):
    assert a.shape==(25,2) and np.isfinite(a).all() and a.min()>0
    old=a[:20].sum(0)
    new=a[20:].sum(0)
    count,volume=np.log(4*new/old)
    size=np.log((new[1]/new[0])/(old[1]/old[0]))
    assert abs(volume-count-size)<1e-12
    return np.array([count,volume,size])


def summarize(year,rows,check,observe=None):
    if year=='2022':
        data,_=transfer.rp.load(check)
    else:
        data,_=transfer.act.study.q.extension(check)
    days,bars=data[:2]
    assert days[-1].startswith(year)
    slots=[d for d in days[:-6] if d.startswith(year)]
    index={d:i for i,d in enumerate(days)}
    sums=np.zeros((len(slots),4))
    start=index[slots[0]]
    for j,(d,s,p,gap) in enumerate(rows):
        if j%500==0:
            check()
        if gap is None:
            continue
        i=index[d]
        def read(symbol):
            b=bars[symbol]
            return changes(np.array([(b[t]['n'],b[t]['v']) for t in days[i-19:i+6]],float))
        payer,peer=read(s),read(p)
        x=payer-peer
        if observe is not None:
            observe(days,i,bars,s,p,payer[1],peer[1],slots)
        assert abs(x[0]-gap)<1e-12 and slots[i-start]==d
        sums[i-start,0]+=1
        sums[i-start,1:]+=x
    active=sums[:,0]>0
    def mean(m):
        v=m.sum(0)
        return v[1:]/v[0]
    avg=mean(sums)
    ref=json.loads((tr.HERE/'dividend_influence_result.json').read_bytes())[year]
    assert sums[:,0].sum()==ref['observed'] and abs(avg[0]-ref['mean'])<1e-12
    first=np.array([d[5:7]<'07' for d in slots])
    daily=(sums[active,1:]/sums[active,:1]).mean(0)
    n=len(slots)
    ix=((np.random.default_rng(929).integers(n,size=(5000,(n+19)//20,1))+np.arange(20))%n).reshape(5000,-1)[:,:n]
    draws=sums[ix].sum(1)
    assert draws[:,0].min()>0
    values=draws[:,1:]/draws[:,:1]
    np.testing.assert_allclose(values[:,1],values[:,0]+values[:,2],atol=1e-12,rtol=0)
    ci=np.quantile(values,[.025,.975],axis=0)
    check()
    return {k:dict(mean=float(avg[j]),halves=[float(mean(sums[m])[j]) for m in (first,~first)],
                   daily=float(daily[j]),interval=ci[:,j].tolist())
            for j,k in enumerate(('count','volume','shares_per_trade'))}


def run(check,observe=None):
    a=np.ones((25,2))
    a[20:,0]=.5
    np.testing.assert_allclose(changes(a),[-np.log(2),0,np.log(2)])
    np.testing.assert_allclose(changes(a*100),changes(a))
    rows={'2022':[],'2023':[]}
    def trace(day,s,p,gap):
        rows[day[:4]].append((day,s,p,gap))
    report=transfer.run(check,trace)
    assert report==json.loads((tr.HERE/'dividend_transfer_result.json').read_bytes())
    return {year:summarize(year,v,check,observe) for year,v in rows.items()}


if __name__=='__main__':
    result=run(tr.idle_check())
    path=tr.HERE/'dividend_volume_result.json'
    if path.exists():
        assert json.loads(path.read_bytes())==result
    path.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    for year,v in result.items():
        for k,r in v.items():
            print(year,k,np.round(100*np.expm1([r['mean'],*r['halves'],r['daily'],*r['interval']]),3))
