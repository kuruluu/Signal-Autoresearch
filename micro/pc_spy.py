"""Chronological SPY transfer for the frozen PC estimator."""
import pc_forecast as pc
import csv,json
from pc_forecast import np,Path,publish
import month_history as mh

def summary(rows,check):
    a=np.asarray(rows)
    result={}
    for name,j,indices in [('close',0,[2,3,4,5]),('next_open',1,[2,6])]:
        y=a[:,j]
        pred=a[:,7]
        loss=(y-pred)**2
        base=(a[:,indices]-y[:,None])**2
        delta=base-loss[:,None]
        halves=[d.mean(0)/b.mean(0) for d,b in zip(np.array_split(delta,2),np.array_split(base,2))]
        gain=delta.mean(0)/base.mean(0)
        rng=np.random.default_rng(819)
        hits=np.zeros(2)
        n=len(a)
        for i in range(40):
            if i%5==0:
                check()
            starts=rng.integers(n,size=(500,(n+7)//8,1))
            ix=((starts+np.arange(8))%n).reshape(500,-1)[:,:n]
            hits+=(delta[ix,:2].mean(1)>=2*delta[:,:2].mean(0)-1e-15).sum(0)
        p=np.minimum(1,4*(hits+1)/20001)
        result[name]=dict(gain=gain.tolist(),halves=np.array(halves).tolist(),adjusted=p.tolist(),
            rmse=float(np.sqrt(loss.mean())),direction=float(np.mean(pred*y>0)),
            pass_gain=bool(min(gain[:2])>=.01 and np.min(np.array(halves)[:,:2])>0))
    return dict(n=len(a),targets=result,level_mse=np.mean(((a[:,[7,2,3,4,5]]-a[:,0,None])*a[:,8,None])**2,0).tolist())

def run():
    check=mh.tr.idle_check()
    check()
    days,o,div=mh.inputs()
    path=Path('research/replication_first/p118_execution_inputs/SPY_1993_2023.csv')
    raw=path.read_bytes()
    assert mh.sha256(raw).hexdigest()=='d4284f173a1c43960b8e7ab8109a529e5ce113e015baa454548247b6018c4174'
    c=np.array([float(r['close']) for r in csv.DictReader(raw.decode().splitlines())])
    assert len(c)==len(days) and days[-1]<'2024'
    cash=div.cumsum()
    op=(o[10:]+cash[10:]-cash[:-10])/o[:-10]-1
    cl=c[10:]/c[:-10]-1
    groups={'earlier':[],'later':[]}
    for t in range(420,len(days)-11,10):
        if t%100==20:
            check()
        if days[t]<'2016'<=days[t+11]:
            continue
        pred,_=pc.predict(c[:t+1],t,True)
        i=t+1
        np.testing.assert_allclose(op[i],(o[i+10]+sum(div[i+1:i+11]))/o[i]-1,atol=1e-12)
        groups['earlier' if days[t]<'2016' else 'later'].append(
            [cl[t],op[i],0,cl[:t-9].mean(),c[t-9:t+1].mean()/c[t]-1,
             c[t-49:t+1].mean()/c[t]-1,op[:t-10].mean(),pred[-1]/c[t]-1,c[t]])
    assert len(groups['earlier'])>=400 and len(groups['later'])>=180
    results={k:summary(rows,check) for k,rows in groups.items()}
    gate={k:all(g['targets'][k]['pass_gain'] for g in results.values()) and
          max(results['later']['targets'][k]['adjusted'])<=.05 for k in ('close','next_open')}
    check()
    publish(Path(__file__).with_name('pc_spy_result.json'),dict(results=results,gate=gate,promotion=False))

if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('assertions required')
    run()
