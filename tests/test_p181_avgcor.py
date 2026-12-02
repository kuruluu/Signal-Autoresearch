import unittest
import pandas as pd
import numpy as np
from researchlab.p181_avgcor import forecast

def sample():
    ix=pd.period_range('1926-07',periods=280,freq='M');r=np.random.default_rng(181)
    x=r.normal(size=len(ix));y=np.r_[0,.01+.02*x[:-1]]
    c=pd.DataFrame(np.tile(x[:,None],(1,len(ix))),index=ix,columns=ix)
    return c,pd.Series(y,index=ix)

class CohortTests(unittest.TestCase):
    def test_known_exposure_target_alignment_and_mean(self):
        c,y=sample();s=forecast(c,y)
        self.assertEqual(str(s.index[0]),'1946-08');self.assertEqual(s.iloc[0].training_pairs,240)
        self.assertAlmostEqual(s.iloc[0].slope,.02)
        self.assertAlmostEqual(s.iloc[0]['mean'],y.iloc[1:241].mean())
        self.assertAlmostEqual(s.iloc[0].forecast,y.iloc[241])
    def test_future_and_cohort_isolation(self):
        c,y=sample();a=forecast(c,y);d=c.copy();z=y.copy()
        d.loc[:,d.columns[260:]]*=5;z.iloc[261:]+=.8
        b=forecast(d,z);np.testing.assert_allclose(a[['forecast','mean']].iloc[:20],b[['forecast','mean']].iloc[:20])
        # Alter one formation cohort only; this must alter its own prediction.
        d=c.copy();d.iloc[240,240]+=1;b=forecast(d,y)
        self.assertAlmostEqual(b.iloc[0].forecast-a.iloc[0].forecast,.02)
        np.testing.assert_allclose(a.forecast.iloc[1:],b.forecast.iloc[1:])
    def test_missing_inputs(self):
        c,y=sample()
        with self.assertRaises(ValueError):forecast(c,y.drop(y.index[20]))
        c.iloc[20,240]=np.nan
        with self.assertRaises(ValueError):forecast(c,y)

if __name__=='__main__':unittest.main()
