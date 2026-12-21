"""Price-unit and interaction checks. No market inputs."""
import os
for key in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):
    os.environ[key]='1'
import numpy as np
import json
from pathlib import Path

def slopes(x,y):
    b,_,rank,_=np.linalg.lstsq(x,y,rcond=None)
    assert rank==x.shape[1]
    return b

def run():
    rng=np.random.default_rng(819)
    output=[]
    for _ in range(500):
        price=np.exp(rng.normal(4,1,100))
        width=price*np.exp(rng.normal(-3,.4,100))
        unit=rng.choice([.25,1.,2.],100)
        p=np.log(price)
        d=np.log(width)
        r=np.log(width/price)
        np.testing.assert_allclose(r,np.log(width*unit/(price*unit)),atol=1e-12)
        np.testing.assert_allclose(d,p+r,atol=1e-12)
        high=(rng.permutation(100)<33).astype(float)
        noise=rng.normal(0,.03,100)
        y=-.01*(p-4)+noise
        y2=y-.02*high*(r+3)
        y3=y-.02*high*(p-4)
        one=np.ones(100)
        targets=np.column_stack([y,y2,y3])
        raw=slopes(np.column_stack([one,d]),y)[1]
        partial=slopes(np.column_stack([one,p,high,d,d*high]),targets)
        def fit(z):
            return slopes(np.column_stack([one,p,high,p*high,z,z*high]),targets)
        controlled=fit(d)
        np.testing.assert_allclose(controlled[-2:],fit(r)[-2:],atol=1e-12)
        output.append([raw,controlled[-2,0],controlled[-1,1],partial[-1,2],controlled[-1,2]])
    mean=np.mean(output,axis=0)
    expected=[-.01/1.16,0,-.02,-.02/1.16,0]
    np.testing.assert_allclose(mean,expected,atol=.002)
    return dict(trials=len(output),mean_slopes=dict(zip(
        ['price_only_naive','price_only_adjusted','range_interaction_adjusted',
         'price_interaction_partial','price_interaction_adjusted'],mean.tolist())),promotion=False)

if __name__=='__main__':
    from publish_result import publish
    out=run()
    publish(Path(__file__).with_name('dollar_range_result.json'),out)
    print(out)
