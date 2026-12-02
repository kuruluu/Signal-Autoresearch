import unittest
import numpy as np
from researchlab.p144_native import allocation,stats
class VolatilityAllocation(unittest.TestCase):
    def setUp(self):
        rng=np.random.default_rng(144);self.r=rng.normal(.005,.04,160);self.f=np.full(160,.001);self.v=rng.uniform(.001,.02,160)
    def test_future_returns_cannot_change_weights(self):
        c,w,_=allocation(self.r,self.f,self.v)
        self.r[120:]=.9
        cc,ww,_=allocation(self.r,self.f,self.v)
        self.assertEqual(c,cc);np.testing.assert_array_equal(w,ww)
    def test_fixed_calibration_cap_and_rf(self):
        c,w,total=allocation(self.r,self.f,self.v)
        self.assertAlmostEqual(c,self.r[:120].std(ddof=1)/(self.r[:120]/self.v[:120]).std(ddof=1))
        self.v[120:]=1e-12
        cc,ww,tt=allocation(self.r,self.f,self.v)
        self.assertEqual(c,cc);np.testing.assert_array_equal(ww,np.full(40,2.))
        np.testing.assert_allclose(tt,2*self.r[120:]+self.f[120:])
    def test_initial_wealth_is_drawdown_peak(self):
        s=stats([-.2,.1],[-.2,.1])
        self.assertAlmostEqual(s['month_end_max_drawdown'],.2)
        self.assertAlmostEqual(s['native_dd_without_initial_wealth'],0)
    def test_invalid_variance_stops(self):
        self.v[121]=0
        with self.assertRaises(ValueError):allocation(self.r,self.f,self.v)
if __name__=='__main__':unittest.main()
