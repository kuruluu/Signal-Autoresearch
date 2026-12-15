"""Direct daily regressions and ex-date reconstruction, offline only."""
import json
import sqlite3
import numpy as np
import down_beta as dbeta
import translation


def rebuild(data,rule,check):
    _,days,opens,_,events,_,_,spy=data
    assert days[-1]<'2024' and days==sorted(set(days))
    r=np.zeros_like(opens,dtype=float)
    m=np.zeros(len(days))
    for i in range(1,len(days)):
        day=days[i]
        cash=np.zeros(9)
        for j,_,rate in events.get(day,()):
            cash[j]+=rate
        r[i]=(opens[i]+cash)/opens[i-1]-1
        m[i]=(spy['opens'][day]+spy['dividends'].get(day,0))/spy['opens'][days[i-1]]-1
    decisions=list(range(next(i for i,d in enumerate(days) if d[:4]=='2019'),len(days)-6,5))
    designs=[]
    responses=[]
    actual=[]
    slope=[]
    counts=[]
    years=[]
    for k,i in enumerate(decisions):
        if k%8==0:
            check()
        history=np.arange(i-125,i+1)
        def beta(j):
            return np.linalg.lstsq(m[j,None],r[j],rcond=None)[0][0]
        def volatility(j):
            return np.log(np.linalg.norm(r[j],axis=0)/np.linalg.norm(m[j]))
        recent=history[-21:]
        extra=(beta(history[m[history]<0])-beta(history[m[history]>0])
               if rule=='asymmetry' else beta(history[-5:])-beta(recent))
        z=np.array([beta(recent),beta(history),volatility(recent),volatility(history),extra]).T
        x=np.column_stack((np.eye(9),z-z.mean(axis=0)))
        if days[i][:4]>='2021':
            mature=[u for u in range(k) if decisions[u]+6<i]
            A=np.vstack([designs[u] for u in mature])
            Y=np.concatenate([responses[u] for u in mature])
            fits=[np.linalg.lstsq(A[:,:width],Y,rcond=None)[0] for width in [-1,None]]
            slope.append(fits[1][-1])
        down=[t for t in range(i+2,i+7) if m[t]<0]
        design=np.vstack([x*m[t] for t in down]) if down else np.empty((0,x.shape[1]))
        y=(r[down]-r[down].mean(axis=1,keepdims=True)).ravel()
        designs.append(design)
        responses.append(y)
        if days[i][:4]>='2021':
            counts.append(len(down))
            years.append(days[i][:4])
            actual.append([np.sum((y-design[:,:len(b)]@b)**2) for b in fits])
    base,full=np.array(actual).T
    n=len(base)
    def gain(ix):
        return float(1-full[ix].sum()/base[ix].sum())
    delta=base-full
    hits=0
    rng=np.random.default_rng(763)
    for _ in range(50):
        starts=rng.integers(n,size=(100,-(-n//8)))
        samples=np.take(delta,starts[:,:,None]+np.arange(8),mode='wrap').reshape(100,-1)[:,:n]
        hits+=int(((samples-delta.mean()).mean(1)>=delta.mean()).sum())
    half=[gain(slice(None,(n+1)//2)),gain(slice((n+1)//2,None))]
    p=min(1.,4*(hits+1)/5001)
    g=gain(slice(None))
    b=float(np.median(slope))
    stats=dict(windows=n,down_days=sum(counts),gain=g,slope=b,halves=half,adjusted_p=p,
               passed=n>=140 and g>=.01 and min(half)>0 and b>0 and p<=.05)
    return stats,{year:gain(np.array(years)==year) for year in sorted(set(years))}


if __name__=='__main__':
    check=translation.idle_check()
    check()
    db=sqlite3.connect((translation.HERE/'state'/'lab.db').as_uri()+'?mode=ro',uri=True)
    report={}
    for group in dbeta.GROUPS:
        data=dbeta.panel.panel() if group=='sector' else dbeta.dt.cohort()[0]
        for rule in dbeta.RULES:
            key=f'N.downbeta1.{group}.{rule}'
            raw,packet=db.execute("select result,packet from tasks where id=? and status='done'",(key,)).fetchone()
            assert json.loads(packet)==dbeta.packet(group,rule)
            result=json.loads(raw)
            assert result['promotion'] is False
            stats,annual=rebuild(data,rule,check)
            for k,v in stats.items():
                if k in ('gain','slope','halves'):
                    np.testing.assert_allclose(v,result['metrics'][k],atol=1e-10,rtol=1e-9)
                else:
                    assert v==result['metrics'][k],(key,k,v,result['metrics'][k])
            report[key]=dict(metrics=result['metrics'],annual_diagnostic=annual,
                             threshold_check_correct=result['correct'])
    check()
    print(json.dumps(report,indent=2,allow_nan=False))
