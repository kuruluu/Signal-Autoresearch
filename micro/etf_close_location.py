"""Paired rank forecast evaluation on two previously viewed ETF panels."""
import json
import numpy as np
import direction_transfer as dt
from direction_transfer import diagnostics as dg,panel,tr


def location(h,l,c):
    if not (np.isfinite([h,l,c]).all() and (h>=c).all() and (c>=l).all()):
        raise ValueError('OHLC mismatch')
    return np.divide(2*c-h-l,h-l,out=np.zeros_like(c,dtype=float),where=h>l)


def evaluate(data,t,y,bars,check,observer=None,trace=None):
    check()
    p,days,o,c,_,_,cash,_=data
    assert days[-1]=='2023-12-29' and len(t)==248 and np.all(np.diff(t)==5)
    rows=[bars[s][-len(days):] for s in p.SYMBOLS]
    assert all([r['t'][:10] for r in col]==days for col in rows)
    def field(k):
        return np.array([[r[k] for r in col] for col in rows],float).T
    np.testing.assert_array_equal(c,field('c'))
    h,l=field('h'),field('l')
    loc=location(h,l,c)
    pressure=np.array([loc[i-4:i+1].mean(0) for i in t])
    for j,i in enumerate(t):
        k=j%9
        ref=sum(0 if h[a,k]==l[a,k] else 2*(c[a,k]-l[a,k])/(h[a,k]-l[a,k])-1
                for a in range(i-4,i+1))/5
        assert abs(ref-pressure[j,k])<1e-10
        assert abs(y[j,k]-(o[i+6,k]-o[i+1,k]+cash[i+6,k]-cash[i+1,k])/o[i+1,k])<1e-10
    x=dg.features(dict(kind='day_reversal',sign=1,formula=dg.f.expression('day_reversal')),data,t)
    x['pressure']=pressure
    scores,_=dg.walk(x,y)
    pred=scores['ridge']
    base=scores['without_pressure']
    dt.verify(x,y,pred)
    z=dg.design(list(x.values()))
    if observer is not None:
        observer(z,y,c[t]/c[t-5]-1)
    b=[]
    for i in range(78,len(y),26):
        assert t[i-2]+6<t[i]<=t[i-1]+6
        train=z[:i-1].reshape(-1,5)
        target=y[:i-1]
        b.append(np.linalg.solve(train.T@train+25*np.eye(5),train.T@(target-target.mean(1,keepdims=True)).ravel())[-1])
    x.pop('pressure')
    dt.verify(x,y,base)
    check()
    ic=panel.corr(pred,y[78:])
    diff=ic-panel.corr(base,y[78:])
    if trace is not None:
        trace([days[i] for i in t[78:]],diff)
    ix=((np.random.default_rng(920).integers(170,size=(5000,22,1))+np.arange(8))%170).reshape(5000,-1)[:,:170]
    pval=min(1.,2*(1+int((diff[ix].mean(1)>=2*diff.mean()).sum()))/5001)
    halves=[[float(v.mean()) for v in np.array_split(a,2)] for a in (ic,diff)]
    return dict(ic=float(ic.mean()),gain=float(diff.mean()),ic_halves=halves[0],gain_halves=halves[1],
                median_slope=float(np.median(b)),adjusted_p=pval,
                passed=bool(diff.mean()>=.01 and min(halves[0]+halves[1])>0 and np.median(b)>0 and pval<=.05))


def run(check,observer=None,trace=None):
    check()
    np.testing.assert_array_equal(location(np.array([2,2,2,1]),np.array([0,0,0,1]),np.array([0,1,2,1])),[-1,0,1,0])
    style,t,y=dt.cohort()
    bars=dt.warmup()
    for group in (dt.src.SYMBOLS[:5],dt.src.SYMBOLS[5:]):
        batch=dt.src.batch(group,'bars')[0]
        for s in group:
            bars[s].extend(batch[s])
    data=panel.panel()
    assert not panel.audit(data)['exclusions']
    sector=data[0].load(panel.DATA/'p06_sector_feasibility_bars.json',panel.BARS)
    u=np.array([data[1].index(style[1][i]) for i in t])
    report=dict(sector=evaluate(data,u,panel.labels(data[2],data[6],u,5),sector,check,observer,trace),
                style=evaluate(style,t,y,bars,check,observer,trace))
    check()
    return report


if __name__=='__main__':
    result=run(tr.idle_check())
    path=tr.HERE/'etf_close_location_result.json'
    if path.exists():
        assert json.loads(path.read_bytes())==result
    path.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print(result)
