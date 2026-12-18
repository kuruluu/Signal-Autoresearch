"""Design diagnostic conditional on observed forecast differences."""
import json
import numpy as np
import interaction_pool as pool

def draws(x,length,seed,check):
    n=len(x)
    rng=np.random.default_rng(seed)
    out=[]
    for j in range(80):
        if j%10==0:
            check()
        start=rng.integers(n,size=(250,(n+length-1)//length,1))
        ix=((start+np.arange(length))%n).reshape(250,-1)[:,:n]
        counts=np.zeros((250,n))
        np.add.at(counts,(np.arange(250)[:,None],ix),1)
        means=counts@x/n
        if j==0:
            np.testing.assert_allclose(means[:4],x[ix[:4]].mean(1),atol=1e-13)
        out.append(means)
    return np.vstack(out)

def evaluate(g,records,check):
    ix=[i for i,v in enumerate(records) if v['trial']=='pool']
    assert g.shape==(170,44) and [records[i]['panel'] for i in ix]==['sector','style']
    x=g-g.mean(0)
    result={}
    for length in (8,4,16):
        cal=draws(x,length,6201,check)
        test=draws(x,length,6202,check)
        sd=cal.std(0,ddof=1)
        assert min(sd)>0
        if length==8:
            replay=((cal.max(1)[:,None]>=g.mean(0)-1e-12).sum(0)+1)/20001
            np.testing.assert_array_equal(replay,[v['family_p'] for v in records])
        report=result[str(length)]={}
        for method in ['single','raw44','scaled44','scaled2']:
            selected=ix if method in ('scaled2','single') else list(range(44))
            scale=sd if method.startswith('scaled') else np.ones_like(sd)
            null=cal[:,selected]/scale[selected]
            threshold=np.sort(null if method=='single' else null.max(1),axis=0)[19000]
            rejected=test[:,selected]>threshold*scale[selected]
            cutoff=threshold*scale[ix]
            noise=test[:,ix]
            hit=noise+.01>cutoff
            rate=float(rejected.any(1).mean()) if method!='single' else float(rejected.mean())
            assert .035<rate<=.06
            needed=cutoff-noise
            report[method]=dict(null_rate=rate,critical=cutoff.tolist(),
                power=hit.mean(0).tolist(),both=float(hit.all(1).mean()),
                shift80=np.quantile(needed,.8,axis=0).tolist(),
                joint80=float(np.quantile(needed.max(1),.8)))
        print(length,[(k,v['power'],v['both']) for k,v in report.items()])
    check()
    dest=pool.tr.HERE/'pool_power_result.json'
    if dest.exists():
        assert json.loads(dest.read_text())==result
    else:
        with dest.open('x') as f:
            json.dump(result,f,indent=2,allow_nan=False)
            f.write('\n')

if __name__=='__main__':
    pool.run(evaluate)
