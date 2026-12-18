"""Paired viewed-window attribution with settlement and whole shares."""
import json
import numpy as np
from sector_core import a, tr, ledger, predict

def interval(x,y,check):
    r=np.stack([x,y],axis=-1)
    assert r.shape==(170,2)
    rng=np.random.default_rng(4831)
    draws=[]
    for i in range(40):
        if i%10==0:
            check()
        start=rng.integers(170,size=(500,22,1))
        ix=((start+np.arange(8))%170).reshape(500,-1)[:,:170]
        g=np.expm1(r[ix].mean(axis=1)*50.4)
        if i==0:
            for j in range(3):
                idx=[(int(k)+h)%170 for k in start[j,:,0] for h in range(8)][:170]
                np.testing.assert_allclose(g[j],np.prod(np.exp(r[idx]),axis=0)**(252/850)-1,atol=1e-12)
        draws.extend(g[:,0]-g[:,1])
    return np.quantile(draws,[.025,.975]).tolist()

def run():
    check=tr.idle_check()
    check()
    frozen=json.loads((tr.HERE/'sector_core_result.json').read_text())
    data,t,y=a.dp.inputs('sector')
    _,days,o,c,_,fields,_,_=data
    assert days[-1]<'2024' and days[t[78]+1]==frozen['start'] and days[t[-1]+6]==frozen['end']
    raw=np.array([a.dp.features(o,c,fields['volume'],i)[:7] for i in t])
    z=np.stack([a.ranks(raw[:,k,:],True) for k in range(7)],axis=2)
    np.testing.assert_array_equal(z,a.ranks(raw,False).transpose(0,2,1))
    core=predict(z/np.maximum(z.std(1,keepdims=True),1e-9),y,t)
    equal=np.zeros_like(core)
    np.testing.assert_allclose(tr.weights(equal[0],'buffered',None),np.full(9,1/9))
    fixture=np.arange(170)*1e-6
    assert interval(fixture,fixture,check)==[0.,0.]
    out=dict(promotion=False)
    with ledger.capture('sector-equal-v1') as books:
        for b in (0,5,15):
            paths=[]
            for name,p in [('core',core),('equal',equal)]:
                check()
                ret=[]
                result=tr.simulate(data,t[78:],p,'buffered',b,returns=ret,model=name)
                paths.append(np.array(ret))
                np.testing.assert_allclose(np.exp(sum(ret))*1e4,result['ending'])
                if name=='core':
                    base=frozen['core'][str(b)]
                    assert result==base
            gap=base['ending']-result['ending']
            if b==0:
                initial=gap
            item=dict(equal=result,delta_cagr=base['cagr']-result['cagr'],
                      delta_halves=np.subtract(base['halves'],result['halves']).tolist(),
                      dollar_gap=gap,differential_drag=initial-gap,
                      interval=interval(*paths,check))
            out[str(b)]=item
            print(b,item)
        assert len(books)==6
        check()
    dest=tr.HERE/'sector_equal_result.json'
    if dest.exists():
        assert json.loads(dest.read_text())==out
    else:
        with dest.open('x') as f:
            json.dump(out,f,indent=2,allow_nan=False)
            f.write('\n')

if __name__=='__main__':
    run()
