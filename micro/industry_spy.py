"""Frozen sector to SPY transfer, forecast only."""
import json
import numpy as np
import translation as tr
import panel

def forecast(x,y,alt=False):
    rows=[]
    for i in range(37,len(y)):
        train=y[:i-1]
        m=train.mean()
        row=[m]
        for k in (1,10):
            a=x[:i-1,:k]
            z=a-a.mean(0)
            if alt:
                b=np.linalg.lstsq(np.vstack([z,6*np.eye(k)]),np.r_[train-m,np.zeros(k)],rcond=None)[0]
            else:
                b=np.linalg.solve(z.T@z+36*np.eye(k),z.T@(train-m))
            row.append(m+(x[i,:k]-a.mean(0))@b)
        rows.append(row)
    return np.array(rows)

def score(y,p):
    loss=(p-y[:,None])**2
    result={}
    for j,name in enumerate(('mean','spy')):
        delta=loss[:,j]-loss[:,2]
        n=len(delta)
        rng=np.random.default_rng(4061)
        hits=0
        for _ in range(40):
            starts=rng.integers(n,size=(500,(n+2)//3,1))
            ix=((starts+np.arange(3))%n).reshape(500,-1)[:,:n]
            hits+=int((delta[ix].mean(1)>=2*delta.mean()-1e-16).sum())
        result[name]=dict(gain=float(delta.mean()/loss[:,j].mean()),
            halves=[float(a.mean()) for a in np.array_split(delta,2)],
            adjusted=min(1.,2*(hits+1)/20001))
    return result

def run():
    check=tr.idle_check()
    check()
    rng=np.random.default_rng(4061)
    fake=rng.normal(size=(100,10))
    target=fake[:,2]-fake[:,3]
    assert score(target[37:],forecast(fake,target))['spy']['gain']>.5
    p,days,o,c,events,fields,div,spy=data=panel.panel()
    assert days[-1]<'2024' and not panel.audit(data)['exclusions']
    t=np.arange(21,len(days)-22,21)
    assert len(t)>=73 and np.all(t[:-2]+22<t[2:])
    prices=np.column_stack([[spy['opens'][d] for d in days],o])
    cash=np.column_stack([np.cumsum([spy['dividends'].get(d,0) for d in days]),div])
    def ret(i,j):
        return (prices[j]+cash[j]-cash[i])/prices[i]-1
    r=ret(t-21,t)
    x=np.column_stack([r[:,0],r[:,1:]-r[:,1:].mean(1,keepdims=True)])/.05
    y=ret(t+1,t+22)[:,0]
    for h,i in enumerate(t):
        for start,end,obs in [(i-21,i,r[h]),(i+1,i+22,[y[h]])]:
            pay=np.zeros(10)
            for d in days[start+1:end+1]:
                pay[0]+=spy['dividends'].get(d,0)
                for k,_,amount in events.get(d,()):
                    pay[k+1]+=amount
            np.testing.assert_allclose(((prices[end]+pay)/prices[start]-1)[:len(obs)],obs,atol=1e-12)
    pred=forecast(x,y)
    np.testing.assert_allclose(pred,forecast(x,y,True),atol=1e-12)
    for i in range(37,len(t)):
        if i%8==0:
            check()
        changed=y[:i+1].copy()
        changed[-2:]+=10
        np.testing.assert_allclose(forecast(x[:i+1],changed)[-1],pred[i-37],atol=1e-12)
    stats=score(y[37:],pred)
    ok=stats['spy']['gain']>.01 and min(stats['spy']['halves'])>0 and stats['mean']['gain']>0 and max(v['adjusted'] for v in stats.values())<=.05
    result=dict(start=days[t[37]+1],end=days[t[-1]+22],n=len(pred),stats=stats,
                passed=ok,promotion=False,inputs=[panel.BARS,panel.DIV,panel.engine.DIGEST])
    check()
    print(result)
    path=tr.HERE/'industry_spy_result.json'
    if path.exists():
        assert json.loads(path.read_text())==result
    else:
        with path.open('x') as f:
            json.dump(result,f,indent=2)
            f.write('\n')

if __name__=='__main__':
    run()
