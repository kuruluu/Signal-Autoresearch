import unittest
import numpy as np
import pandas as pd
from researchlab.p194_takeover import design,stats,bootstrap_stats


class TakeoverTests(unittest.TestCase):
    def test_known_factor_alpha_units_and_paired_bootstrap(self):
        rng=np.random.default_rng(194);idx=pd.period_range('2000-01',periods=120,freq='M')
        f=pd.DataFrame(rng.normal(0,.02,size=(120,3)),index=idx,columns=['Mkt-RF','SMB','HML'])
        # Ideal zero-cost spread: no subtraction of a cash return.
        y=.004+f@np.array([.2,.7,-.3]);yy,x=design(y,f)
        self.assertAlmostEqual(stats(yy,x)[1],.048)
        ix=rng.integers(0,120,size=(100,120));means,alphas=bootstrap_stats(yy,x,ix)
        np.testing.assert_allclose(alphas,.048,atol=1e-12)
        np.testing.assert_allclose(means,12*yy[ix].mean(1))
        self.assertAlmostEqual(stats(yy*100,x)[1],4.8)

    def test_misalignment_not_silently_inner_joined(self):
        rng=np.random.default_rng(195);idx=pd.period_range('2000-01',periods=30,freq='M')
        f=pd.DataFrame(rng.normal(size=(30,3)),index=idx,columns=['Mkt-RF','SMB','HML']);y=pd.Series(rng.normal(size=30),index=idx)
        with self.assertRaises(ValueError):design(y,f.iloc[1:])


if __name__=='__main__':unittest.main()
