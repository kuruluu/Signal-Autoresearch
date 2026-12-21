"""Paired date attribution conditional on archived exit labels."""
import os
for k in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):
    os.environ[k]='1'
import numpy as np
from exit_price import ROOT,audit,publish
import translation as tr

def diff(a):
    assert (a[...,0]>0).all()
    v=a[...,1:]/a[...,:1]
    return v[...,0,:]-v[...,1,:]

def summarize(a,check):
    n=len(a)
    total=a.sum(0)
    daily=a/np.maximum(a[:,:,:1],1)
    leave=diff(total-a)
    draws=[]
    rng=np.random.default_rng(819)
    for i in range(40):
        check()
        starts=rng.integers(n,size=(500,(n+7)//8,1))
        ix=((starts+np.arange(8))%n).reshape(500,-1)[:,:n]
        batch=a[ix].sum(1)
        draws.extend(diff(batch[(batch[:,:,0]>0).all(1)]))
    out=dict(event_counts=total[:,0].tolist(),dates=daily[:,:,0].sum(0).tolist(),
        means=(total[:,1:]/total[:,:1]).tolist(),contrast=diff(total).tolist(),
        date_contrast=diff(daily.sum(0)).tolist(),low=leave.min(0).tolist(),high=leave.max(0).tolist(),
        draws=len(draws),interval=np.quantile(draws,[.025,.975],axis=0).tolist())
    for values in [*out['means'],out['contrast'],out['date_contrast']]:
        assert abs(values[0]-sum(values[1:4]))<1e-8
    return out

def run():
    check=tr.idle_check()
    check()
    data=tr.panel.panel()
    src,days,o,_,_,_,cash,spy=data
    assert not tr.panel.audit(data)['exclusions'] and days[-1]<'2024'
    start=days.index('2020-07-22')
    schedule=list(range(start,days.index('2023-12-06'),5))
    assert len(schedule)==170
    folders=sorted((ROOT/'state/ledgers').glob('delayed_exit-*'))
    books=audit(folders[0],'15',True)
    assert all(audit(f,'15',True)==books for f in folders[1:])
    s=np.array([spy['opens'][d] for d in days])
    div=np.array([spy['dividends'].get(d,0.) for d in days])
    market=(np.diff(s)+div[1:])/s[:-1]
    funds=(np.diff(o,axis=0)+np.diff(cash,axis=0))/o[:-1]
    cubes={k:np.zeros((170,2,6)) for k in ('price','total')}
    for g,group in enumerate(('select','unselected')):
        for (date,symbol),(bp,_) in books[group].items():
            i=days.index(date)
            t=schedule.index(i)
            j=list(src.SYMBOLS).index(symbol)
            x=market[i-64:i-1]
            x=x-x.mean()
            beta=x@funds[i-64:i-1,j]/(x@x)
            for mode,arr in cubes.items():
                use=mode=='total'
                spy_bp=10000*(s[i+2]-s[i]+use*div[i+1:i+3].sum())/s[i]
                panel=10000*(o[i+2]-o[i]+use*(cash[i+2]-cash[i]))/o[i]
                if not use:
                    np.testing.assert_allclose(panel[j],bp,atol=1e-8)
                arr[t,g]+=np.array([1,panel[j],spy_bp,panel.mean()-spy_bp,
                                    panel[j]-panel.mean(),panel[j]-beta*spy_bp])
    results={k:summarize(a,check) for k,a in cubes.items()}
    assert results['total']['event_counts']==[27,84]
    check()
    publish(ROOT/'exit_attribution_result.json',dict(results=results,promotion=False,
        columns=['fund','SPY','basket_minus_SPY','fund_minus_basket','fund_minus_beta_SPY']))

if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('requires assertions')
    run()
