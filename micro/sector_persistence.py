"""Single causal two-observation smoothing diagnostic."""
import json
import numpy as np
from sector_core import tr,a,predict,ledger
from sector_equal import interval

def smooth(x):
    r=np.rint(a.ranks(x,False)*18).astype(int)
    return np.vstack([r[0],(r[1:]+r[:-1])/2])

def run():
    check=tr.idle_check()
    check()
    fixture=np.tile(np.arange(9.),(6,1))
    changed=fixture.copy()
    changed[-1]=changed[-1,::-1]
    np.testing.assert_array_equal(smooth(changed)[:-1],smooth(fixture)[:-1])
    np.testing.assert_allclose(tr.weights(smooth(changed)[-1],'buffered',None),np.full(9,1/9))
    def read(name):
        return json.loads((tr.HERE/('sector_'+name+'_result.json')).read_text())
    frozen=read('core')
    control=read('equal')
    data,t,y=a.dp.inputs('sector')
    _,days,o,c,_,fields,_,_=data
    assert days[-1]<'2024' and days[t[78]+1]==frozen['start'] and days[t[-1]+6]==frozen['end']
    raw=np.array([a.dp.features(o,c,fields['volume'],i)[:7] for i in t])
    z=a.ranks(raw,False).transpose(0,2,1)
    core=predict(z/np.maximum(z.std(1,keepdims=True),1e-9),y,t)
    blend=smooth(core)
    np.testing.assert_allclose(blend[1:]/18,np.stack([a.ranks(core[i-1:i+1],True).mean(0)
                                                  for i in range(1,len(core))]),atol=1e-15)
    def corr(x,y):
        return float(tr.panel.corr(x,y).mean())
    out=dict(promotion=False,adjacent=corr(core[1:],core[:-1]),
             fresh=corr(core[1:],y[79:]),stale=corr(core[:-1],y[79:]))
    for name,x in [('core',core),('blend',blend)]:
        weights=np.array([tr.weights(row,'buffered',None) for row in x])
        drift=np.abs(np.diff(weights,axis=0))
        out[name]=dict(mean_abs=float(drift.mean()),one_way=float(drift.sum(1).mean()/2))
    eligible=True
    with ledger.capture('sector-persistence-v1') as books:
        for b in ('0','5','15'):
            paths={}
            stats={}
            for name,p in [('core',core),('equal',np.zeros_like(core)),('blend',blend)]:
                check()
                paths[name]=[]
                stats[name]=tr.simulate(data,t[78:],p,'buffered',int(b),model=name,returns=paths[name])
                np.testing.assert_allclose(np.exp(sum(paths[name]))*1e4,stats[name]['ending'])
            assert stats['core']==frozen['core'][b] and stats['equal']==control[b]['equal']
            m=stats['blend']
            item=out[b]=dict(simulation=m)
            for k in ('core','equal'):
                diff=np.subtract(m['halves'],stats[k]['halves']).tolist()
                item[k]=dict(delta=m['cagr']-stats[k]['cagr'],halves=diff,
                             interval=interval(paths['blend'],paths[k],check))
                if b!='0':
                    eligible &= min(diff)>0 and m['turnover']<stats['core']['turnover']
        assert len(books)==9
        check()
    out['further_study']=eligible
    dest=tr.HERE/'sector_persistence_result.json'
    if dest.exists():
        assert json.loads(dest.read_text())==out
    else:
        with dest.open('x') as f:
            json.dump(out,f,indent=2,allow_nan=False)
            f.write('\n')
    print(out)

if __name__=='__main__':
    run()
