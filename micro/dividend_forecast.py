"""Selected retrospective forecast transfer. No orders or forward data."""
import calendar
from datetime import date
import json
import numpy as np
import dividend_volume as volume
tr=volume.tr


def features(days,i,bars):
    d=date.fromisoformat(days[i])
    c,v,n=np.array([(bars[t]['c'],bars[t]['v'],bars[t]['n']) for t in days[i-24:i+1]],float).T
    assert len(c)==25 and min(c.min(),v.min(),n.min())>0
    return [1,*[np.log(x[-5:].mean()/x[:-5].mean()) for x in (v,n)],
            *[np.log(x[-20:].mean()) for x in (v,n)],c[-1]/c[-6]-1,
            (c[-20:]/c[-21:-1]-1).std(),*[int(d.weekday()==j) for j in range(1,5)],
            int(d.day<=7),int(d.day>calendar.monthrange(d.year,d.month)[1]-7)]


def fit(x,y):
    b=np.linalg.lstsq(x,y,rcond=None)[0]
    q,r=np.linalg.qr(x)
    np.testing.assert_allclose(b,np.linalg.solve(r,q.T@y),rtol=0,atol=1e-9)
    return b


def run(check):
    check()
    samples={'2022':[],'2023':[]}
    calendars={}
    def observe(days,i,bars,s,p,a,b,slots):
        day=days[i]
        year=day[:4]
        assert days[i+5][:4]==year
        calendars[year]=slots
        for name,flag,label in ((s,1,a),(p,0,b)):
            x=features(days,i,bars[name])
            if len(samples[year])%500==0:
                check()
                assert features(days[:i+1],i,{k:bars[name][k] for k in days[i-24:i+1]})==x
            samples[year].append((day,x+[flag],label))
    report=volume.run(check,observe)
    assert report==json.loads((tr.HERE/'dividend_volume_result.json').read_bytes())
    assert max(r[0] for r in samples['2022'])<min(r[0] for r in samples['2023'])
    def data(year,count):
        dates,x,y=zip(*samples[year])
        x,y=np.array(x),np.array(y)
        assert len(y)==2*count
        assert abs((y[::2]-y[1::2]).mean()-report[year]['volume']['mean'])<1e-12
        return np.array(dates),x,y
    _,x,y=data('2022',4270)
    dates,z,target=data('2023',4366)
    for effect in (0.,-.03):
        assert abs(fit(x,x[:,1]+effect*x[:,-1])[-1]-effect)<1e-10
    return evaluate(check,x,y,z,target,dates,calendars['2023'])


def evaluate(check,x,y,z,target,dates,slots):
    check()
    coef=fit(x,y)
    base=z[:,:-1]@fit(x[:,:-1],y)-target
    aug=z@coef-target
    gain=base**2-aug**2
    def reduction(mask):
        return float(gain[mask].sum()/(base[mask]**2).sum())
    overall=reduction(slice(None))
    halves=[reduction(m) for m in (dates<'2023-07',dates>='2023-07')]
    ids=np.searchsorted(slots,dates)
    assert np.array_equal(np.array(slots)[ids],dates)
    n=len(slots)
    totals=np.bincount(ids,weights=gain-gain.mean(),minlength=n)
    counts=np.bincount(ids,minlength=n)
    idx=((np.random.default_rng(930).integers(n,size=(5000,(n+19)//20,1))+np.arange(20))%n).reshape(5000,-1)[:,:n]
    boot=totals[idx].sum(1)/counts[idx].sum(1)
    assert np.isfinite(boot).all()
    p=(1+int(np.sum(boot>=gain.mean())))/5001
    mae=float(1-abs(aug).mean()/abs(base).mean())
    zero=float(1-aug@aug/(target@target))
    check()
    return dict(training_pairs=len(y)//2,test_pairs=len(target)//2,beta=float(coef[-1]),
                mse_gain=overall,mae_gain=mae,vs_zero=zero,halves=halves,p=p,
                payer=reduction(z[:,-1]==1),peer=reduction(z[:,-1]==0),
                passed=bool(coef[-1]<0 and overall>=.005 and min(halves+[mae,zero])>0 and p<=.025))


if __name__=='__main__':
    result=run(tr.idle_check())
    path=tr.HERE/'dividend_forecast_result.json'
    if path.exists():
        assert json.loads(path.read_bytes())==result
    path.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print(result)
