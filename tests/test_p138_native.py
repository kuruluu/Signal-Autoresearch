import unittest
import numpy as np
from researchlab.p138_native import forecasts

class NativeShortInterest(unittest.TestCase):
    def test_direct_trend_refit_matches_first_forecast(self):
        rng=np.random.default_rng(185);x=rng.normal(size=30)+np.arange(30)*.1;r=rng.normal(size=30)
        pred,_=forecasts(x,r,20);t=np.column_stack([np.ones(20),np.arange(1,21)])
        e=x[:20]-t@np.linalg.lstsq(t,x[:20],rcond=None)[0];e/=e.std(ddof=1)
        b=np.linalg.lstsq(np.column_stack([np.ones(19),e[:-1]]),r[1:20],rcond=None)[0]
        self.assertAlmostEqual(pred[0],b[0]+b[1]*e[-1])
    def test_current_future_observations_do_not_enter_forecast(self):
        rng=np.random.default_rng(138);x=rng.normal(size=30);r=rng.normal(size=30);a,b=forecasts(x,r,20)
        x[20:]=1e5;r[20:]=-1e5;c,d=forecasts(x,r,20)
        self.assertAlmostEqual(a[0],c[0]);self.assertAlmostEqual(b[0],d[0])
    def test_baseline_includes_first_return(self):
        x=np.sin(np.arange(30));r=np.arange(30);_,b=forecasts(x,r,20)
        self.assertAlmostEqual(b[0],r[:20].mean())

if __name__=='__main__':unittest.main()
