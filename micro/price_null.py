"""Synthetic null accounting for correlation among overlapping squared errors."""
import os
for k in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):
    os.environ[k]='1'
import json,hashlib,sqlite3
from pathlib import Path
import numpy as np
from publish_result import publish

def run():
    root=Path(__file__).resolve().parent/'state/papers'
    with sqlite3.connect((root/'reading.db').as_uri()+'?mode=ro',uri=True) as db:
        key,meta=db.execute('select id,meta from papers where rowid=29').fetchone()
    info=json.loads(meta)
    assert 'journal.pone.0230124' in info['url']
    assert hashlib.sha256((root/'inbox'/info['file']).read_bytes()).hexdigest()==key
    h,n=10,2000
    # Gaussian fourth moment gives corr(X^2,Y^2)=corr(X,Y)^2.
    inflation=1+2*sum((1-j/n)*(1-j/h)**2 for j in range(1,h))
    assert np.isclose(inflation,sum((n-abs(j))*(h-abs(j))**2 for j in range(1-h,h))/(n*h*h))
    rng=np.random.default_rng(819)
    x=rng.normal(size=(100,n+60)).cumsum(1)
    future=np.lib.stride_tricks.sliding_window_view(x[:,50:],h,axis=1)[:,:n]
    metrics={}
    for m in (1,10,50):
        extra=(m-1)*(2*m-1)/(6*m)
        walk=np.tril(np.ones((m+h,m+h)))
        coeff=walk[m:]-walk[:m].mean(0)
        expected=np.arange(1,h+1)+extra
        np.testing.assert_allclose((coeff**2).sum(1),expected)
        trailing=np.lib.stride_tricks.sliding_window_view(x[:,50-m:],m,axis=1)[:,:n].mean(2)
        measured=((future-trailing[:,:,None])**2).mean((0,1))
        np.testing.assert_allclose(measured,expected,rtol=.055)
        metrics[str(m)]=dict(day10=float(expected[-1]),sum_mse=float(expected.sum()),
                            simulated_day10=float(measured[-1]),persistence_reduction=1-h/float(expected[-1]))
    return dict(source=key,metrics=metrics,se_multiplier=inflation**.5,
                equivalent_independent_squared_errors=n/inflation,promotion=False)

if __name__=='__main__':
    out=run()
    publish(Path(__file__).with_name('price_null_result.json'),out)
    print(out)
