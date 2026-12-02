import unittest
import numpy as np
from researchlab.p138_short_interest import standardized_linear_residual as residual

class RecursiveDetrending(unittest.TestCase):
    def test_positive_scale_and_affine_trend_invariance(self):
        rng=np.random.default_rng(138);x=rng.normal(size=200);t=np.arange(200)
        np.testing.assert_allclose(residual(x),residual(5*x+20+.1*t),atol=1e-12)
    def test_reproject_full_sample_series_recovers_prior_residuals(self):
        rng=np.random.default_rng(138);x=rng.normal(size=300)+np.arange(300)*.03
        np.testing.assert_allclose(residual(residual(x)[:200]),residual(x[:200]),atol=1e-12)
    def test_future_values_cancel_after_prior_only_reprojection(self):
        rng=np.random.default_rng(138);x=rng.normal(size=300)+np.arange(300)*.03
        prior=residual(residual(x)[:200]);x[200:]+=100
        np.testing.assert_allclose(prior,residual(residual(x)[:200]),atol=1e-11)

if __name__=='__main__':unittest.main()
