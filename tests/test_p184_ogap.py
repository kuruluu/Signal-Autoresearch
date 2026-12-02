import unittest
import numpy as np
import pandas as pd
from researchlab.p184_ogap import forecast

def sample():
    ix=pd.period_range('1945-01',periods=280,freq='M');allix=pd.period_range('1944-07',ix[-1],freq='M');r=np.random.default_rng(184);x=pd.Series(r.normal(size=len(allix)),index=allix)
    y=pd.Series(np.r_[0,.01-.03*x.loc[ix[:-1]-6].to_numpy()],index=ix)
    c=pd.DataFrame(np.tile(x.to_numpy()[:,None],(1,len(allix))),index=allix,columns=allix)
    return c,y

class DelayedGapTests(unittest.TestCase):
    def test_dates_known_slope_and_mean(self):
        c,y=sample();s=forecast(c,y);a=s.iloc[0]
        self.assertEqual(str(s.index[0]),'1965-02');self.assertEqual(a.cohort,'1964-07');self.assertEqual(a.feature_month,'1964-07')
        self.assertEqual(a.training_pairs,240);self.assertAlmostEqual(a.slope,-.03);self.assertAlmostEqual(a.forecast,a.actual);self.assertAlmostEqual(a['mean'],y.iloc[1:241].mean())
    def test_cohort_lag_and_future_isolation(self):
        c,y=sample();a=forecast(c,y);d=c.copy();z=y.copy();d.loc[:,d.columns>=pd.Period('1966-01')]*=5;z.loc['1967-01':]+=.3;b=forecast(d,z)
        np.testing.assert_allclose(a[['forecast','mean']].iloc[:17],b[['forecast','mean']].iloc[:17])
        d=c.copy();d.loc[pd.Period('1964-07'),pd.Period('1964-07')]+=1;b=forecast(d,y)
        self.assertAlmostEqual(b.iloc[0].forecast-a.iloc[0].forecast,-.03)
    def test_missing_calendar_and_features(self):
        c,y=sample()
        with self.assertRaises(ValueError):forecast(c,y.drop(y.index[20]))
        c.loc[pd.Period('1944-07'),pd.Period('1964-07')]=np.nan
        with self.assertRaises(ValueError):forecast(c,y)

if __name__=='__main__':unittest.main()
