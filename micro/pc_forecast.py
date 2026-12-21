"""Reduced-dimension price estimate on fully matured training windows."""
import os
for k in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):
    os.environ[k]='1'
from pathlib import Path
import numpy as np
from publish_result import publish

M,H=50,10

def predict(prices,t,verify=False):
    p=np.asarray(prices[:t+1],float)
    if len(p)!=t+1 or not np.isfinite(p).all() or p.min()<=0:
        raise ValueError('price history')
    w=.98**np.arange(1000)
    w=w[w>=.001]
    rows=np.lib.stride_tricks.sliding_window_view(p,M+H)[::-1][:len(w)]
    if len(rows)!=len(w):
        raise ValueError('incomplete window')
    assert rows[0,-1]==p[-1] and rows[0,M-1]==p[-H-1]
    scaled=rows/rows[:,M-1,None]
    mean=scaled.mean(0)
    x=(scaled-mean)*np.sqrt(w[:,None]/w.sum())
    current=p[-M:]/p[-1]-mean[:M]
    cov=x.T@x
    values,v=np.linalg.eigh(cov)
    if values[-1]<=0:
        raise ValueError('no variance')
    k=int(np.searchsorted(np.cumsum(values[::-1]),.85*values.sum()))+1
    a=v[:M,-k:]
    if np.linalg.cond(a)>1e8 or k>M:
        raise ValueError('unstable projection')
    g=np.linalg.solve(a.T@a,a.T)
    reduced=g@cov[:M,:M]@g.T
    if np.linalg.cond(reduced)>1e8:
        raise ValueError('unstable covariance')
    z=cov[M:,:M]@g.T@np.linalg.solve(reduced,g@current)
    if verify:
        _,s,vt=np.linalg.svd(x,full_matrices=False)
        assert k==1+np.searchsorted(np.cumsum(s*s),.85*(s@s))
        basis=vt[:k,:M].T
        train=np.linalg.lstsq(basis,x[:,:M].T,rcond=None)[0].T
        test=np.linalg.lstsq(basis,current,rcond=None)[0]
        alt=test@np.linalg.lstsq(train,x[:,M:],rcond=None)[0]
        np.testing.assert_allclose(z,alt,rtol=1e-8,atol=1e-11)
    return (mean[M:]+z)*p[-1],k

def run():
    rng=np.random.default_rng(819)
    losses=[]
    counts=[]
    for j in range(32):
        p=100+rng.normal(0,.25,501).cumsum()
        for t in range(420,500,10):
            forecast,k=predict(p,t,verify=j==0)
            counts.append(k)
            if j==0:
                altered=p.copy()
                altered[t+1:]=np.nan
                np.testing.assert_array_equal(predict(altered,t)[0],forecast)
                np.testing.assert_allclose(predict(7*p,t)[0],forecast*7,atol=1e-9,rtol=0)
            drift=(p[H:t+1]-p[:t+1-H]).mean()
            estimates=[forecast[-1],p[t],p[t]+drift,p[t-9:t+1].mean(),p[t-49:t+1].mean()]
            losses.append((np.array(estimates)-p[t+H])**2)
    paths=np.array(losses).reshape(32,8,5).mean(1)
    return dict(mse=dict(zip(['pc','last','drift','ma10','ma50'],paths.mean(0).tolist())),
                paths_beating_last=int(sum(paths[:,0]<paths[:,1])),paths=len(paths),
                components=[min(counts),max(counts)],promotion=False)

if __name__=='__main__':
    result=run()
    publish(Path(__file__).with_name('pc_forecast_result.json'),result)
    print(result)
