"""Operating characteristics only. No prospective market data."""
import json
import math
import numpy as np
import spy_frozen as sf
tr=sf.tr


def history(check):
    original=json.loads((tr.HERE/"spy_frozen_result.json").read_bytes())
    assert sf.run(check)==original
    days,rows=sf.audit.build_records()
    train=[(x,y) for i,x,y in rows if days[i+6]<"2013"]
    models=sf.fit(*map(np.asarray,zip(*train)))
    a=[]
    for i,x,y in rows:
        if days[i]<"2016":
            continue
        pred=sf.predict(models,np.asarray(x))
        u,v=(pred[:,0]-y)**2
        z=y-pred[:,1]
        q=np.expm1(z)-z
        a.append([u,u-v,q[0]-q[1]])
    a=np.array(a)
    assert a.shape==(401,3)
    np.testing.assert_allclose([a[:,1].sum()/a[:,0].sum(),a[:,2].mean()],
                               [original["gain"],original["qlike"]],rtol=0,atol=1e-10)
    return a


def run(check):
    a=history(check)
    check()
    rng=np.random.default_rng(909)
    starts=np.random.default_rng(908).integers(160,size=(5000,20))
    ix=((starts[:,:,None]+np.arange(8))%160).reshape(5000,160)
    weights=np.array([np.bincount(row,minlength=160) for row in ix],float)/160
    np.testing.assert_allclose(weights.sum(1),1)
    report={}
    for length in (4,8,16):
        draws=rng.integers(len(a),size=(2000,160//length,1))
        ids=((draws+np.arange(length))%len(a)).reshape(2000,160)
        b,d,q=a[ids].transpose(2,0,1)
        avg=d.mean(1)
        halves=d.reshape(2000,2,80).mean(2).min(1)
        base=b.mean(1)
        qmean=q.mean(1)
        p=np.empty((2000,3))
        shifts=np.array([1.,.5,0.])
        for j in range(0,len(d),100):
            if j%400==0:
                check()
            block=slice(j,j+100)
            simulated=weights@d[block].T
            for k,s in enumerate(shifts):
                delta=s*a[:,1].mean()
                cutoff=2*avg[block]-delta
                p[block,k]=(1+(simulated>=cutoff).sum(0))/5001
                if j==0:
                    test=d[0]-delta
                    direct=test[ix].mean(1)
                    np.testing.assert_allclose(simulated[:,0]-delta,direct,atol=1e-12,rtol=0)
                    assert p[0,k]==(1+(direct>=2*test.mean()).sum())/5001
        result={}
        for k,name in enumerate(("null","half","full")):
            delta=shifts[k]*a[:,1].mean()
            sig=p[:,k]<=.05
            passed=sig & (avg-delta>=.01*base) & (halves>delta) & (qmean>shifts[k]*a[:,2].mean())
            rate=float(passed.mean())
            result[name]=dict(significant=float(sig.mean()),accepted=rate,
                              mc_se=math.sqrt(rate*(1-rate)/len(d)))
        report[str(length)]=result
    check()
    return dict(paths_per_length=2000,decisions=160,scenarios=report,
                review=any(r["null"]["accepted"]>.06 or r["full"]["accepted"]<.80 for r in report.values()))


if __name__=="__main__":
    result=run(tr.idle_check())
    path=tr.HERE/"spy_power_result.json"
    if path.exists():
        assert json.loads(path.read_bytes())==result
    path.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print(result)
