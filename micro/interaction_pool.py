"""Retrospective forecast combination. No trading interface."""
import json
import sqlite3
import numpy as np
import auto_discovery as a
import translation as tr

def adjust(d,check):
    n=len(d)
    center=d-d.mean(0)
    hits=np.zeros(d.shape[1])
    rng=np.random.default_rng(6201)
    for b in range(80):
        if b%10==0:
            check()
        starts=rng.integers(n,size=(250,(n+7)//8,1))
        ix=((starts+np.arange(8))%n).reshape(250,-1)[:,:n]
        counts=np.zeros((250,n))
        np.add.at(counts,(np.arange(250)[:,None],ix),1)
        null=counts@center/n
        if b==0:
            np.testing.assert_allclose(null[:3],center[ix[:3]].mean(1),atol=1e-13)
        hits+=(null.max(1)[:,None]>=d.mean(0)-1e-12).sum(0)
    return (hits+1)/20001

def run(observer=None,design_review=None):
    check=tr.idle_check()
    check()
    np.testing.assert_allclose(adjust(np.tile([0.,.1],(170,1)),check),[1.,1/20001])
    db=sqlite3.connect((tr.HERE/'state/lab.db').as_uri()+'?mode=ro',uri=True)
    def read(i,step):
        key=f'N.discovery2.{i:03d}.'+step
        return json.loads(db.execute("select result from tasks where id=? and status='done'",(key,)).fetchone()[0])
    records=[]
    gains=[]
    pooled=[]
    dates=None
    for panel in a.PANELS:
        data,t,y=a.dp.inputs(panel)
        days=[data[1][i] for i in t]
        assert days[-1]<'2024' and (dates is None or dates==days)
        dates=days
        forecasts=[]
        for i in range(1,23):
            check()
            if i<=21:
                reg=read(i,'propose')
                v=read(i,'verify')
                assert v['verified'] and v['pair']==[reg['anchor'],reg['partner']]
                s=read(i,'score')['scores'][panel]
                z=a.design(data,t,reg,False)
                p,slope=a.forecast(z,y,t,False)
                alt,beta=a.forecast(z,y,t,True)
                np.testing.assert_allclose(p,alt,atol=1e-12)
                np.testing.assert_allclose(slope,beta,atol=1e-12)
                forecasts.append(p)
            else:
                p=np.mean(forecasts,axis=0)
                np.testing.assert_allclose(p,sum(reversed(forecasts))/21,atol=1e-12)
            base,full=[tr.panel.corr(x,y[78:]) for x in p]
            delta=full-base
            gains.append(delta)
            if i==22:
                pooled.append((base,delta))
            if i<=21:
                np.testing.assert_allclose([full.mean(),delta.mean(),slope],[s['ic'],s['gain'],s['slope']],atol=1e-10)
            halves=lambda x:[float(v.mean()) for v in np.array_split(x,2)]
            records.append(dict(panel=panel,trial=i if i<=21 else 'pool',
                base=float(base.mean()),full=float(full.mean()),gain=float(delta.mean()),
                full_halves=halves(full),gain_halves=halves(delta),
                direction=bool(slope>0) if i<=21 else None))
    for row,pval in zip(records,adjust(np.column_stack(gains),check),strict=True):
        row['family_p']=float(pval)
        row['local_screen']=bool(pval<=.05 and row['gain']>=.01 and
            min(row['full_halves']+row['gain_halves'])>0 and row['direction'] is not False)
        if row['trial']=='pool' or row['local_screen']:
            print(row)
    check()
    out=dict(first=dates[78],last=dates[-1],promotion=False,records=records)
    path=tr.HERE/'interaction_pool_result.json'
    if path.exists():
        assert json.loads(path.read_text())==out
    else:
        with path.open('x') as f:
            json.dump(out,f,indent=2,allow_nan=False)
            f.write('\n')

    if design_review is not None:
        design_review(np.column_stack([v for pair in pooled for v in pair]),check)
    if observer is not None:
        observer(np.column_stack(gains),records,check)

if __name__=='__main__':
    run()
