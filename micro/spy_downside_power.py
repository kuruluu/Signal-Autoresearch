"""Paired loss simulation, no model retuning."""
import json
import numpy as np
import spy_complements as sc
tr=sc.tr


def circular(rng,n,block,draws):
    start=rng.integers(n,size=(draws,(n+block-1)//block,1))
    return ((start+np.arange(block))%n).reshape(draws,-1)[:,:n]


def simulate(rows,rng,check):
    u,v,q,year=np.array(rows).T
    d=u-v
    n=len(d)
    ix=circular(np.random.default_rng(910),n,8,5000)
    weights=np.array([np.bincount(row,minlength=n) for row in ix],float)/n
    out={}
    for length in (4,8,16):
        check()
        ids=circular(rng,n,length,1000)
        a=d[ids]
        avg=a.mean(1)
        base=u[ids].mean(1)
        quality=q[ids].mean(1)
        stability=np.minimum.reduce([a[:,j].mean(1) for j in np.array_split(np.arange(n),2)]+
                                    [a[:,year!=y].mean(1) for y in np.unique(year)])
        shifts=np.array([1.,.5,0.])
        p=np.empty((3,1000))
        for j in range(0,1000,100):
            if j%300==0:
                check()
            s=slice(j,j+100)
            samples=weights@a[s].T
            for k,h in enumerate(shifts):
                delta=h*d.mean()
                p[k,s]=(1+(samples>=2*avg[s]-delta).sum(0))/5001
                if j==0:
                    test=a[0]-delta
                    direct=sc.report(np.column_stack([u[ids[0]],u[ids[0]]-test,
                                                      q[ids[0]]-h*q.mean(),year]))
                    assert min(1.,8*p[k,0])==direct['adjusted_p']
                    assert direct['passes']==bool(8*p[k,0]<=.05 and avg[0]-delta>=.01*base[0]
                        and stability[0]>delta and quality[0]>h*q.mean())
        out[str(length)]={}
        for k,name in enumerate(('null','half','full')):
            delta=shifts[k]*d.mean()
            practical=((avg-delta>=.01*base)&(stability>delta)&(quality>shifts[k]*q.mean()))
            adjusted=8*p[k]<=.05
            out[str(length)][name]=np.stack([p[k]<=.05,adjusted,practical,adjusted&practical])
    return out


def run(check):
    check()
    scores={}
    assert sc.run(check,scores.update)==json.loads((tr.HERE/'spy_complements_result.json').read_bytes())
    rng=np.random.default_rng(917)
    early,late=[simulate(scores['down'][era],rng,check) for era in ('earlier','later')]
    result={}
    for b in early:
        result[b]={}
        for name,a in early[b].items():
            z=late[b][name]
            result[b][name]={era:dict(zip(('raw','adjusted','practical','passed'),mask.mean(1).tolist()))
                             for era,mask in [('early',a),('late',z),('both',a&z)]}
    check()
    return result


if __name__=='__main__':
    report=run(tr.idle_check())
    path=tr.HERE/'spy_downside_power_result.json'
    if path.exists():
        assert json.loads(path.read_bytes())==report
    path.write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    for b,r in report.items():
        print(b,r['full'],r['null']['both']['passed'],r['half']['both']['passed'])
