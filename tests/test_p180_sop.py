import unittest
import numpy as np
import pandas as pd
from researchlab.p180_sop import forecasts

def sample():
    ix=pd.period_range('1927-12',periods=310,freq='M');n=np.arange(len(ix))
    return pd.DataFrame({'P':100*np.exp(.004*n),'E':5*np.exp(.003*n),'D':3*np.exp(.004*n)},index=ix)

class SOPTests(unittest.TestCase):
    def test_units_identity_and_first_forecast(self):
        p=sample();s=forecasts(p)
        self.assertEqual(str(s.index[0]),'1948-01')
        self.assertAlmostEqual(s.growth.iloc[0],.003)
        self.assertAlmostEqual(s.dividend.iloc[0],np.log1p(.03/12))
        self.assertAlmostEqual(s['mean'].iloc[0],s.actual.iloc[0])
        t=240;self.assertAlmostEqual(s.growth.iloc[0],np.log(p.E).diff().iloc[1:t+1].mean())
    def test_future_invariance(self):
        p=sample();a=forecasts(p);q=p.copy();q.loc[q.index[260]:,['P','D','E']]*=3;b=forecasts(q)
        np.testing.assert_allclose(a[['SOP','mean']].iloc[:20],b[['SOP','mean']].iloc[:20])
        self.assertEqual(a.formation.iloc[0],'1947-12')
    def test_invalid_calendar_and_levels(self):
        p=sample()
        with self.assertRaises(ValueError):forecasts(p.drop(p.index[50]))
        p.iloc[5,p.columns.get_loc('E')]=0
        with self.assertRaises(ValueError):forecasts(p)

if __name__=='__main__':unittest.main()
