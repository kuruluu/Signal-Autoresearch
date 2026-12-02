import unittest
import numpy as np
from researchlab.p140_native import forecasts, one_forecast

class TechnicalPCR(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng(140)
        self.x = rng.normal(size=(35,14))
        self.y = rng.normal(size=35)

    def test_future_inputs_and_current_target_do_not_enter(self):
        a,b = forecasts(self.x,self.y,25)
        self.x[25:] = 1e5
        self.y[25:] = -1e5
        c,d = forecasts(self.x,self.y,25)
        self.assertAlmostEqual(a[0],c[0])
        self.assertAlmostEqual(b[0],d[0])

    def test_loading_sign_cancels(self):
        self.assertAlmostEqual(one_forecast(self.x,self.y,1),one_forecast(self.x,self.y,-1))

    def test_covariance_eigenvector_reference(self):
        z = (self.x-self.x.mean(0))/self.x.std(0,ddof=1)
        _,v = np.linalg.eigh(z.T@z)
        score = z@v[:,-1]
        beta = np.linalg.lstsq(np.column_stack([np.ones(34),score[:-1]]),self.y[1:],rcond=None)[0]
        self.assertAlmostEqual(one_forecast(self.x,self.y),beta[0]+beta[1]*score[-1])

    def test_standardization_and_baseline(self):
        a,b = forecasts(self.x,self.y,25)
        c,_ = forecasts(self.x*np.arange(1,15)+100,self.y,25)
        np.testing.assert_allclose(a,c,atol=1e-12)
        self.assertAlmostEqual(b[0],self.y[:25].mean())

if __name__ == '__main__':
    unittest.main()
