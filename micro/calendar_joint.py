"""Fixed calendar additions and leave-one-out comparisons on viewed dates."""
import json
import numpy as np
import calendar_volume_audit as audit
cv=audit.cv
tr=audit.tr


def slopes(a,t,y):
    # Remove the common controls before estimating the calendar coefficients.
    q=np.linalg.qr(a,mode='reduced')[0]
    z=t-q@(q.T@t)
    return np.linalg.solve(z.T@z,z.T@(y-q@(q.T@y)))


def study(a,b,u,w,dates,events,weights):
    flags=np.repeat(np.array([[r[name] for name in cv.RULES] for r in events],float),9,axis=0)
    t,z=np.split(flags,[len(a)])
    assert (flags.sum(1)<=1).all()
    x=np.column_stack([a,t])
    test=np.column_stack([b,z])
    coef=cv.solve(x,u)
    np.testing.assert_allclose(coef[-3:],slopes(a,t,u),rtol=0,atol=1e-10)
    for planted in (np.zeros(3),np.array([.1,.2,.3])):
        np.testing.assert_allclose(slopes(a,t,a[:,0]+t@planted),planted,atol=1e-10)
    residual=(test@coef-w).reshape(-1,9)
    loss=(residual**2).mean(1)
    years=np.array([int(d[:4]) for d in dates[len(a)//9:]])
    out={}
    for k,key in enumerate(('baseline',*cv.RULES)):
        train,valid=(a,b) if k==0 else (np.delete(x,k-4,axis=1),np.delete(test,k-4,axis=1))
        other=(valid@cv.solve(train,u)-w).reshape(-1,9)
        base=(other**2).mean(1)
        d=base-loss
        def gain(m):
            return float(d[m].sum()/base[m].sum())
        g=gain(slice(None))
        halves=[gain(h) for h in np.array_split(np.arange(len(d)),2)]
        annual=[gain(years==y) for y in (2021,2022,2023)]
        p=min(1.,8*(1+int((weights@(d-d.mean())>=d.sum()).sum()))/5001)
        out[key]=dict(gain=g,halves=halves,annual=annual,adjusted_p=p,
            mae=float(1-abs(residual).sum()/abs(other).sum()),
            passed=bool(p<=.05 and min(halves)>0 and (k!=0 or g>=.005)))
    return dict(slopes=coef[-3:].tolist(),comparisons=out,
                passed=bool(min(coef[-3:])>0 and all(r['passed'] for r in out.values())))


def run(check):
    result={}
    def collect(group,*args):
        check()
        result[group]=study(*args)
    original=audit.run(check,joint=collect)
    assert original==json.loads((tr.HERE/'calendar_volume_audit_result.json').read_bytes())
    check()
    return result


if __name__=='__main__':
    result=run(tr.idle_check())
    path=tr.HERE/'calendar_joint_result.json'
    if path.exists():
        assert json.loads(path.read_bytes())==result
    path.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    for group,r in result.items():
        print(group,r['passed'],r['slopes'])
        for name,v in r['comparisons'].items():
            print(name,v['gain'],v['adjusted_p'],v['halves'])
