"""Hypothetical single-readout design for downside risk. Offline only."""
import json
import numpy as np
from spy_downside_power import circular,sc,tr


def run(check):
    check()
    scores={}
    replay=sc.run(check,scores.update)
    if replay!=json.loads((tr.HERE/'spy_complements_result.json').read_bytes()):
        raise ValueError('Historical loss replay failed')
    ix=circular(np.random.default_rng(918),160,8,5000)
    weights=np.array([np.bincount(row,minlength=160) for row in ix],float)/160
    rng=np.random.default_rng(919)
    out={}
    feasible=True
    for era in ('earlier','later'):
        u,v,q,_=np.array(scores['down'][era]).T
        d=u-v
        out[era]={}
        for length in (4,8,16):
            starts=rng.integers(len(u),size=(2000,160//length,1))
            ids=((starts+np.arange(length))%len(u)).reshape(2000,160)
            base=u[ids].mean(1)
            a=d[ids]
            avg=a.mean(1)
            quality=q[ids].mean(1)
            weaker=a.reshape(2000,2,80).mean(2).min(1)
            p=np.empty((3,2000))
            shifts=np.array([1.,.5,0.])
            for j in range(0,len(a),100):
                if j%400==0:
                    check()
                s=slice(j,j+100)
                means=weights@a[s].T
                for k,h in enumerate(shifts):
                    delta=h*d.mean()
                    p[k,s]=(1+(means>=2*avg[s]-delta).sum(0))/5001
                    if j==0:
                        test=a[0]-delta
                        direct=(1+((test[ix]-test.mean()).mean(1)>=test.mean()).sum())/5001
                        assert p[k,0]==direct
            rows={}
            for k,name in enumerate(('null','half','full')):
                h=shifts[k]
                gain=(avg-h*d.mean())/base
                eligibility=(gain>=.01)&(quality>h*q.mean())
                passed=eligibility&(p[k]<=.025)
                rate=float(passed.mean())
                rows[name]=dict(stat=float((p[k]<=.025).mean()),
                                raw=float((p[k]<=.05).mean()),
                                practical=float(eligibility.mean()),
                                both_halves=float((weaker>h*d.mean()).mean()),
                                passed=rate,se=float(np.sqrt(rate*(1-rate)/len(a))))
            out[era][str(length)]=rows
            feasible &= rows['null']['stat']<=.035 and rows['full']['passed']>=.8
    check()
    return dict(feasible=feasible,templates=out)


if __name__=='__main__':
    report=run(tr.idle_check())
    path=tr.HERE/'spy_downside_design_result.json'
    if path.exists():
        assert json.loads(path.read_bytes())==report
    path.write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    for era,blocks in report['templates'].items():
        for b,r in blocks.items():
            print(era,b,r['null']['stat'],r['half']['passed'],r['full']['passed'],r['full']['raw'])
