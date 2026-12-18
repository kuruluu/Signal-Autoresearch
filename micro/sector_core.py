"""Viewed-sample attribution only. Run in a guarded idle slot."""
import json
import sqlite3
import numpy as np
import auto_discovery as a
import translation as tr
import ledger
from interaction_gate_audit import audit

def predict(z,y,t):
    # Duplicate last column only as the unused interaction slot.
    x=np.concatenate([z,z[:,:,-1:]],axis=2)
    p,q=[a.forecast(x,y,t,v)[0][0] for v in (False,True)]
    np.testing.assert_allclose(p,q,atol=1e-12,rtol=0)
    return p

def run():
    check=tr.idle_check()
    check()
    root=tr.HERE
    assert audit()==json.loads((root/'interaction_gate_audit.json').read_text())
    db=sqlite3.connect((root/'state/lab.db').as_uri()+'?mode=ro',uri=True)
    data,t,y=a.dp.inputs('sector')
    _,days,o,c,_,fields,_,_=data
    raw=np.array([a.dp.features(o,c,fields['volume'],i)[:7] for i in t])
    z=a.ranks(raw,False).transpose(0,2,1)
    z=z/np.maximum(z.std(1,keepdims=True),1e-9)
    models={name:predict(z[:,:,:k],y,t) for k,name in [(1,'day'),(5,'prices'),(7,'core')]}
    changed=y.copy()
    changed[77:]+=np.arange(9)
    np.testing.assert_allclose(predict(z,changed,t)[:26],models['core'][:26],atol=1e-12)
    pool=[]
    for i in range(1,17):
        check()
        def get(step):
            return json.loads(db.execute("select result from tasks where id=? and status='done'",
                (f'N.discovery2.{i:03d}.'+step,)).fetchone()[0])
        design=a.design(data,t,get('propose'),False)
        np.testing.assert_allclose(design[:,:,:7],z,atol=1e-12)
        p=predict(design[:,:,:-1],y,t)
        s=get('score')['scores']['sector']
        np.testing.assert_allclose(tr.ideal(p,y[78:])['ic'],s['ic']-s['gain'],atol=1e-10)
        pool.append(p)
    models['mean16']=np.mean(pool,axis=0)
    t=t[78:]
    out=dict(start=days[t[0]+1],end=days[t[-1]+6],promotion=False)
    with ledger.capture('sector-core-v1') as books:
        out['SPY']=tr.panel.spy_hold(data,t,1.)
        for name,p in models.items():
            item=out[name]=dict(ic=tr.ideal(p,y[78:])['ic'])
            for b in (0,5,15):
                check()
                ret=[]
                r=tr.simulate(data,t,p,'buffered',b,returns=ret,model=name)
                np.testing.assert_allclose(np.exp(sum(ret))*10000,r['ending'])
                item[str(b)]=r
            print(name,item['ic'],[item[str(b)]['cagr'] for b in (0,5,15)])
        assert len(books)==13
        check()
    path=root/'sector_core_result.json'
    if path.exists():
        assert json.loads(path.read_text())==out
    else:
        with path.open('x') as f:
            json.dump(out,f,indent=2,allow_nan=False)
            f.write('\n')

if __name__=='__main__':
    run()
