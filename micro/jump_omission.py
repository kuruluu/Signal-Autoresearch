"""Leave one style fund out of the entire fitted interaction."""
import json
import sqlite3
import numpy as np
import auto_discovery as a
import translation as tr

def design(raw,keep,exact):
    cols=[a.f.ranks(c[:,keep]) for c in raw]
    x,y=cols[-2:]
    if exact:
        scale=2*len(keep)
        x,y=np.rint(scale*x),np.rint(scale*y)
    cols.append(a.f.ranks(x*y))
    z=np.stack(cols,axis=2)
    return z/np.maximum(z.std(1,keepdims=True),1e-9)

def fit(z,y,t):
    p,b=a.forecast(z,y,t,False)
    q,c=a.forecast(z,y,t,True)
    np.testing.assert_allclose(p,q,atol=1e-12)
    np.testing.assert_allclose(b,c,atol=1e-12)
    return p,b

def score(p,y):
    base,full=[tr.panel.corr(v,y[78:]) for v in p]
    return float((full-base).mean())

def run():
    check=tr.idle_check()
    check()
    db=sqlite3.connect((tr.HERE/'state/lab.db').as_uri()+'?mode=ro',uri=True)
    reg=json.loads(db.execute("select result from tasks where id='N.discovery2.018.propose'").fetchone()[0])
    assert (reg['anchor'],reg['partner'],reg['sign'])==('jump','liquidity',1)
    frozen=json.loads((tr.HERE/'feature_phase_result.json').read_text())['N.discovery2.018']['phases']
    data,t0,_=a.dp.inputs('style')
    src,days,o,c,_,fields,div,_=data
    names=src.SYMBOLS
    assert len(names)==9 and days[-1]<'2024' and t0[-1]+10<len(days)
    result={s:[] for s in names}
    audit=[]
    for phase in range(5):
        check()
        t=t0+phase
        y=tr.panel.labels(o,div,t,5)
        base=np.array([a.dp.features(o,c,fields['volume'],i)[:7] for i in t])
        jump=np.array([(c[i-20:i+1]/c[i-21:i]).max(0) for i in t])
        liq=np.array([fields['dollar'][i-20:i+1].mean(0) for i in t])
        raw=np.array([*base.transpose(1,0,2),jump,liq])
        z=design(raw,np.arange(9),False)
        np.testing.assert_allclose(z,a.design(data,t,reg,False),atol=1e-12)
        p,b=fit(z,y,t)
        np.testing.assert_allclose([score(p,y),b],[frozen[phase]['gain'],frozen[phase]['slope']],atol=1e-11)
        exact=design(raw,np.arange(9),True)
        alt,slope=fit(exact,y,t)
        audit.append(dict(original=score(p,y),exact=score(alt,y),slope=slope,
                          changed_dates=int(np.any(abs(z-exact)>1e-10,axis=(1,2)).sum())))
        for j,s in enumerate(names):
            check()
            keep=np.delete(np.arange(9),j)
            z8=design(raw,keep,False)
            np.testing.assert_array_equal(z8,design(raw,keep,True))
            if phase==0:
                fake=raw.copy()
                fake[:,:,j]=1e8
                np.testing.assert_array_equal(z8,design(fake,keep,False))
            q,b8=fit(z8,y[:,keep],t)
            result[s].append(dict(gain=score(q,y[:,keep]),slope=b8,fixed=score(p[:,:,keep],y[:,keep])))
    summary={}
    for s,rows in result.items():
        g=[r['gain'] for r in rows]
        summary[s]=dict(mean=float(np.mean(g)),positive=sum(v>0 for v in g),
            slope=float(np.median([r['slope'] for r in rows])),fixed=float(np.mean([r['fixed'] for r in rows])))
        print(s,summary[s])
    print(audit)
    out=dict(phases=result,summary=summary,ties=audit,promotion=False,
             breadth=all(min(v['mean'],v['slope'])>0 for v in summary.values()))
    check()
    path=tr.HERE/'jump_omission_result.json'
    if path.exists():
        assert json.loads(path.read_text())==out
    else:
        with path.open('x') as f:
            json.dump(out,f,indent=2,allow_nan=False)
            f.write('\n')

if __name__=='__main__':
    run()
