"""Relative ETF performance conditional on matched-horizon price change."""
import json
import numpy as np
import direction_transfer as dt
from direction_transfer import diagnostics as dg,panel,tr


def contrast(o,c,t):
    idx=t[:,None]+np.arange(-4,1)
    night=np.log(o[idx]/c[idx-1]).sum(1)
    day=np.log(c[idx]/o[idx]).sum(1)
    np.testing.assert_allclose(night+day,np.log(c[t]/c[t-5]),atol=1e-12,rtol=0)
    return night-day


def evaluate(data,t,y,check,trace=None):
    check()
    _,days,o,c,_,_,cash,_=data
    assert days[-1]=='2023-12-29' and len(t)==248 and np.all(np.diff(t)==5)
    assert all(t[j-2]+6<t[j]<=t[j-1]+6 for j in range(78,len(t),26))
    x=dg.features(dict(kind='day_reversal',sign=1,formula=dg.f.expression('day_reversal')),data,t)
    x['matched']=c[t]/c[t-5]-1
    x['split']=contrast(o,c,t)
    for j in range(0,len(t),25):
        end=t[j]+1
        np.testing.assert_array_equal(contrast(o[:end],c[:end],t[:j+1]),x['split'][:j+1])
    scores,_=dg.walk(x,y)
    dt.verify(x,y,scores['ridge'])
    x.pop('split')
    dt.verify(x,y,scores['without_split'])
    check()
    ic=panel.corr(scores['ridge'],y[78:])
    diff=ic-panel.corr(scores['without_split'],y[78:])
    if trace is not None:
        trace([days[i] for i in t[78:]],diff)
    clean=(cash[t]==cash[t-5]).all(1)[78:]
    assert clean.any()
    ix=((np.random.default_rng(921).integers(170,size=(5000,22,1))+np.arange(8))%170).reshape(5000,-1)[:,:170]
    p=min(1.,2*(1+int(np.sum(diff[ix].mean(1)>=2*diff.mean())))/5001)
    a,b=[[float(z.mean()) for z in np.array_split(v,2)] for v in (ic,diff)]
    return dict(ic=float(ic.mean()),gain=float(diff.mean()),ic_halves=a,gain_halves=b,
                clean_dates=int(clean.sum()),clean_gain=float(diff[clean].mean()),adjusted_p=p,
                passed=bool(min(a+b)>0 and diff.mean()>=.01 and p<=.05))


def run(check,trace=None):
    check()
    c=np.ones((6,3))
    c[-1]=[2,2,1]
    o=np.ones_like(c)
    o[-1,0]=2
    np.testing.assert_allclose(contrast(o,c,np.array([5])),[[np.log(2),-np.log(2),0]])
    style,t,y=dt.cohort()
    data=panel.panel()
    assert not panel.audit(data)['exclusions']
    u=np.array([data[1].index(style[1][i]) for i in t])
    result=dict(sector=evaluate(data,u,panel.labels(data[2],data[6],u,5),check,trace),
                style=evaluate(style,t,y,check,trace))
    check()
    return result


if __name__=='__main__':
    result=run(tr.idle_check())
    path=tr.HERE/'etf_session_split_result.json'
    if path.exists():
        assert json.loads(path.read_bytes())==result
    path.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print(result)
