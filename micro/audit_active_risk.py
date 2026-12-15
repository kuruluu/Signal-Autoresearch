"""Replay all forecasts directly from ex-date events and ETF/benchmark opens."""
import json
import sqlite3
import numpy as np
import active_risk as study
import translation


def rebuild(data,rule,check):
    _,days,opens,_,events,fields,_,spy=data
    assert days==sorted(set(days)) and days[-1]<'2024'
    active=np.zeros_like(opens,dtype=float)
    m=np.zeros(len(days))
    for i in range(1,len(days)):
        d=days[i]
        div=np.zeros(9)
        for j,_,v in events.get(d,()):
            div[j]+=v
        m[i]=(spy['opens'][d]+spy['dividends'].get(d,0))/spy['opens'][days[i-1]]-1
        active[i]=(opens[i]+div)/opens[i-1]-1-m[i]
    vol=fields['volume']
    def level(z):
        return np.log(np.maximum(np.sum(z**2,axis=0)/len(z),1e-12))
    decisions=list(range(next(i for i,d in enumerate(days) if d[:4]=='2019'),len(days)-6,5))
    rows=[]
    labels=[]
    scores=[]
    slopes=[]
    years=[]
    for k,i in enumerate(decisions):
        if k%8==0:
            check()
        cols=[np.eye(9)]
        for n in (5,21,63):
            idx=np.arange(i-n+1,i+1)
            cols.extend((level(active[idx]),np.repeat(level(m[idx]),9)))
        if rule=='participation':
            z=np.log(vol[i-4:i+1].sum(0)/5)-np.log(vol[i-25:i-4].sum(0)/21)
            extra=z-z.mean()
        else:
            squares=np.square(active[i-20:i+1])
            extra=np.array([max(v)/sum(v) if sum(v)>0 else 0. for v in squares.T])
        design=np.column_stack(cols+[extra])
        if days[i][:4]>='2021':
            count=sum(j+6<i for j in decisions[:k])
            A=np.vstack(rows[:count])
            b=np.concatenate(labels[:count])
            forecasts=[]
            for width in (-1,None):
                beta=np.linalg.lstsq(A[:,:width],b,rcond=None)[0]
                forecasts.append(design[:,:width]@beta)
            slopes.append(beta[-1])
            years.append(days[i][:4])
        outcome=level(active[i+2:i+7])
        if days[i][:4]>='2021':
            scores.append([np.mean((f-outcome)**2) for f in forecasts])
        rows.append(design)
        labels.append(outcome)
    base,full=np.asarray(scores).T
    n=len(base)
    def gain(idx):
        return float(1-full[idx].sum()/base[idx].sum())
    delta=base-full
    rng=np.random.default_rng(815)
    hits=0
    for _ in range(50):
        starts=rng.integers(n,size=(100,-(-n//8)))
        draws=np.take(delta,starts[:,:,None]+np.arange(8),mode='wrap').reshape(100,-1)[:,:n]
        hits+=int(((draws-delta.mean()).mean(1)>=delta.mean()).sum())
    halves=[gain(slice(None,(n+1)//2)),gain(slice((n+1)//2,None))]
    p=min(1.,4*(hits+1)/5001)
    g=gain(slice(None))
    s=float(np.median(slopes))
    sign=s>0 if rule=='participation' else s<0
    stats=dict(windows=n,gain=g,halves=halves,slope=s,adjusted_p=p,
               passed=n>=140 and g>=.01 and min(halves)>0 and sign and p<=.05)
    return stats,{yr:gain(np.array(years)==yr) for yr in sorted(set(years))}


if __name__=='__main__':
    check=translation.idle_check()
    check()
    db=sqlite3.connect((translation.HERE/'state'/'lab.db').as_uri()+'?mode=ro',uri=True)
    report={}
    for group in study.GROUPS:
        data=study.panel.panel() if group=='sector' else study.dt.cohort()[0]
        for rule in study.RULES:
            key=f'N.active1.{group}.{rule}'
            raw,packet=db.execute("select result,packet from tasks where id=? and status='done'",(key,)).fetchone()
            assert json.loads(packet)==study.packet(group,rule)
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
