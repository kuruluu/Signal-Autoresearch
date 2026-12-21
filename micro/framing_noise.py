"""Measurement controls only. No market observations or inference worker."""
import os
for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[key]='1'
import json
from pathlib import Path
import numpy as np

def slopes(m,y):
    if len(m)<=3 or min(sum(m>0),sum(m<=0))<4:
        raise ValueError('insufficient sign coverage')
    x=np.column_stack((np.ones(len(m)),m,np.maximum(m,0)))
    beta,_,rank,_=np.linalg.lstsq(x,y,rcond=None)
    if rank!=3:
        raise ValueError('degenerate market')
    z=x[:,2]-x[:,:2]@np.linalg.lstsq(x[:,:2],x[:,2],rcond=None)[0]
    np.testing.assert_allclose(z@y/(z@z),beta[2],rtol=1e-9,atol=1e-10)
    se=np.sqrt(((y-x@beta)**2).sum(0)/(len(m)-3)/(z@z))
    return beta[2],se

def run():
    m=np.linspace(-.02,.02,21)
    planted=np.array([-.6,0,.6])
    y=.001+m[:,None]+np.maximum(m[:,None],0)*planted
    np.testing.assert_allclose(slopes(m,y)[0],planted,atol=1e-12)
    rng=np.random.default_rng(819)
    sigma=np.linspace(.005,.025,9)
    rows=[]
    for i in range(1000):
        m=rng.normal(0,.01,21)
        if min(sum(m>0),sum(m<=0))<4:
            continue
        y=m[:,None]+sigma*rng.normal(size=(21,9))
        b,se=slopes(m,y)
        if not rows:
            b2,se2=slopes(m,3*y)
            np.testing.assert_allclose(b2/se2,b/se)
        rows.append([abs(b),abs(b/se)])
    values=np.array(rows)
    ranks=values.argsort(2).argsort(2)-4
    ic=ranks@np.arange(-4,5)/60
    assert ic[:,0].mean()>.2 and abs(ic[:,1].mean())<.08
    return dict(windows=len(rows),raw_mean_rank_corr=float(ic[:,0].mean()),
                scaled_mean_rank_corr=float(ic[:,1].mean()),
                mean_raw_by_noise=values[:,0].mean(0).tolist(),promotion=False)

if __name__=='__main__':
    out=run()
    dest=Path(__file__).with_name('framing_noise_result.json')
    if dest.exists():
        assert json.loads(dest.read_text())==out
    else:
        dest.write_text(json.dumps(out,indent=2)+'\n')
    print(out)
