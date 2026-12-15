"""Nested risk baseline diagnostic on viewed samples."""
import json
import numpy as np
import down_beta as study
import translation


def compare(data,check):
    t,x,m,y,start=study.sample(data,'asymmetry')
    x=x[:,:,:-1]
    losses=[]
    for i in range(start,len(t)):
        if i%10==0:
            check()
        past=(t[:,None]+6<t[i])&(m<0)
        A=(x[:,None,:,:]*m[:,:,None,None])[past].reshape(-1,x.shape[2])
        b=y[past].ravel()
        z=y[i,m[i]<0]
        row=[float((z*z).sum())]
        for width in (9,x.shape[2]):
            beta=np.linalg.lstsq(A[:,:width],b,rcond=None)[0]
            if width==9:
                denom=(m[past]**2).sum()
                np.testing.assert_allclose(beta,(y[past]*m[past][:,None]).sum(0)/denom,atol=1e-12)
            prediction=x[i,:,:width]@beta
            row.append(float(np.square(z-m[i,m[i]<0,None]*prediction).sum()))
        losses.append(row)
    zero,static,dynamic=np.array(losses).T
    n=len(static)
    assert n==150
    delta=static-dynamic
    def gain(j):
        return float(delta[j].sum()/static[j].sum())
    starts=np.random.default_rng(763).integers(n,size=(5000,(n+7)//8,1))
    indices=((starts+np.arange(8))%n).reshape(5000,-1)[:,:n]
    p=min(1.,2*(1+int((delta[indices].mean(1)>=2*delta.mean()).sum()))/5001)
    halves=[gain(j) for j in np.array_split(np.arange(n),2)]
    years=np.array([data[1][i][:4] for i in t[start:]])
    worst=int(np.argmax((m[start:]**2).sum(1)))
    g=gain(slice(None))
    return dict(windows=n,static_vs_zero=float(1-static.sum()/zero.sum()),
                gain=g,halves=halves,adjusted_p=p,passed=g>=.01 and min(halves)>0 and p<=.05,
                yearly={year:gain(years==year) for year in sorted(set(years))},
                omitted=data[1][t[start+worst]],omit_gain=gain(np.arange(n)!=worst))


if __name__=='__main__':
    check=translation.idle_check()
    check()
    results={}
    for group in study.GROUPS:
        data=study.panel.panel() if group=='sector' else study.dt.cohort()[0]
        results[group]=compare(data,check)
        check()
    print(json.dumps(results,indent=2,allow_nan=False))
