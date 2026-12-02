import unittest
import pandas as pd
import numpy as np
from researchlab.p183_svix import forecast

class SVIXTests(unittest.TestCase):
    def sample(self):
        ix=pd.period_range('1995-01',periods=40,freq='M');c=pd.DataFrame(.12,index=ix,columns=ix)
        return c,pd.Series(np.arange(40)*.001,index=ix),pd.Series(0.,index=ix)
    def test_units_and_alignment(self):
        c,y,rf=self.sample();s=forecast(c,y,rf)
        self.assertEqual(str(s.index[0]),'1996-02');self.assertAlmostEqual(s.forecast.iloc[0],.01)
        self.assertAlmostEqual(s['mean'].iloc[0],y.iloc[:13].mean());self.assertAlmostEqual(s.actual.iloc[0],y.iloc[13])
        rf.iloc[12]=.002;s=forecast(c,y,rf);self.assertAlmostEqual(s.forecast.iloc[0],.01002)
    def test_future_invariance(self):
        c,y,rf=self.sample();a=forecast(c,y,rf);d=c.copy();z=y.copy();f=rf.copy();d.iloc[20:,20:]*=3;z.iloc[20:]+=.5;f.iloc[20:]+=.01
        b=forecast(d,z,f);np.testing.assert_allclose(a[['forecast','mean']].iloc[:8],b[['forecast','mean']].iloc[:8])
    def test_invalid_inputs(self):
        c,y,rf=self.sample()
        with self.assertRaises(ValueError):forecast(c,y.drop(y.index[5]),rf)
        c.iloc[12,12]=-.1
        with self.assertRaises(ValueError):forecast(c,y,rf)

if __name__=='__main__':unittest.main()
