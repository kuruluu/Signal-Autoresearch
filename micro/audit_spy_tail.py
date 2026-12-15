"""Reconstruct scale and tail forecasts independently of worker fits."""
import json
import math
import sqlite3
import numpy as np
import spy_tail as tail
sv=tail.sv


def rebuild(check):
    days,o,cash=sv.audit.sr.mh.inputs()
    ds,records=sv.audit.build_records()
    assert ds==days and days[-1]<'2024'
    v=sv.source()
    rows=[(i,[1.,*x,math.log(v[days[i-1]])],y) for i,x,y in records
          if days[i-1]>='2004' and days[i-1] in v]
    t,X,Y=map(np.asarray,zip(*rows))
    history=[]
    results={'early':[],'late':[]}
    for j,i in enumerate(t):
        if j%40==0:
            check()
        mask=t+6<i
        if mask.sum()<104 or days[i]<'2016'<=days[i+6]:
            continue
        b=Y[mask]
        scale=[]
        for cols in (list(range(8)),list(range(9)),[*range(8),9],list(range(10))):
            a=X[mask][:,cols]
            q,r=np.linalg.qr(a,mode='reduced')
            beta=np.linalg.solve(r,q.T@b)
            scale.append(math.sqrt(5*np.exp(b+(X[j,cols]-a)@beta).mean()))
        scale=np.array(scale+[1.])
        resolved=[z for exit_day,z in history if exit_day<i]
        if len(resolved)>=104:
            pred=np.quantile(resolved,.1,axis=0,method='inverted_cdf')*scale
        outcome=(o[i+6]+sum(cash[i+2:i+7]))/o[i+1]-1
        if len(resolved)>=104:
            results['early' if days[i]<'2016' else 'late'].append((days[i],pred,outcome))
        history.append((i+6,outcome/scale))
    return results


def audit(rows,model,claimed):
    days,q,r=map(np.asarray,zip(*rows))
    breach=r[:,None]<q
    losses=(r[:,None]-q)*(.1-breach.astype(float))
    base=losses[:,tail.MODELS.index(model)]
    joint=losses[:,3]
    d=base-joint
    n=len(d)
    def gain(ix):
        return float(1-joint[ix].sum()/base[ix].sum())
    halves=[gain(slice(None,(n+1)//2)),gain(slice((n+1)//2,None))]
    rng=np.random.default_rng(816)
    hits=0
    for _ in range(50):
        starts=rng.integers(n,size=(100,-(-n//8)))
        draws=np.take(d,starts[:,:,None]+np.arange(8),mode='wrap').reshape(100,-1)[:,:n]
        hits+=int(((draws-d.mean()).mean(1)>=d.mean()).sum())
    p=min(1.,6*(hits+1)/5001)
    rate=breach.mean(0)
    g=gain(slice(None))
    flat=float(1-joint.sum()/losses[:,4].sum())
    assert claimed['n']==n and p==claimed['adjusted_p']
    np.testing.assert_allclose([g,*halves,flat,*rate[3:]],
        [claimed['gain'],*claimed['halves'],claimed['vs_unscaled'],claimed['breach'],claimed['unscaled_breach']],
        rtol=1e-8,atol=1e-10)
    assert claimed['passed']==bool(g>=.01 and min(halves)>0 and flat>0 and .07<=rate[3]<=.13 and p<=.05)
    return dict(first=str(days[0]),last=str(days[-1]),joint_breaches=int(breach[:,3].sum()),
                comparator_breaches=int(breach[:,tail.MODELS.index(model)].sum()),
                unscaled_breaches=int(breach[:,4].sum()))


if __name__=='__main__':
    check=sv.tr.idle_check()
    check()
    db=sqlite3.connect((sv.tr.HERE/'state'/'lab.db').as_uri()+'?mode=ro',uri=True)
    periods=rebuild(check)
    report={}
    for model in tail.MODELS:
        check()
        raw,p=db.execute("select result,packet from tasks where id=? and status='done'",
                         ('N.spytail1.'+model,)).fetchone()
        assert json.loads(p)==tail.packet(model)
        result=json.loads(raw)
        assert result['promotion'] is False
        m=result['metrics']
        counts={k:audit(rows,model,m[k]) for k,rows in periods.items()}
        assert m['passed']==all(m[k]['passed'] for k in periods)
        report[model]=dict(metrics=m,counts=counts,threshold_check_correct=result['correct'])
    check()
    print(json.dumps(report,indent=2,allow_nan=False))
