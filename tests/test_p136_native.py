import unittest
import numpy as np
from researchlab.p136_native import pooled_forecasts

class NativePooling(unittest.TestCase):
    def test_matches_explicit_stacked_ols(self):
        rng=np.random.default_rng(136);y=rng.normal(size=(20,3));u=rng.normal(size=20);pred,_=pooled_forecasts(y,u,10)
        train=y[1:10];x=np.tile(u[:9],3);design=np.column_stack([np.repeat(np.eye(3),9,axis=0),x]);b=np.linalg.lstsq(design,train.T.ravel(),rcond=None)[0]
        np.testing.assert_allclose(pred[0],b[:3]+b[3]*u[9])
    def test_baseline_includes_first_month(self):
        y=np.arange(40).reshape(20,2);u=np.arange(20)**2;_,baseline=pooled_forecasts(y,u,10)
        np.testing.assert_allclose(baseline[0],y[:10].mean(0))
    def test_no_current_or_future_target_leak(self):
        rng=np.random.default_rng(10);y=rng.normal(size=(20,3));u=rng.normal(size=20);p,b=pooled_forecasts(y,u,10)
        y[10:]=1000;u[10:]=2000;q,c=pooled_forecasts(y,u,10)
        np.testing.assert_allclose(p[0],q[0]);np.testing.assert_allclose(b[0],c[0])

if __name__=='__main__':unittest.main()
