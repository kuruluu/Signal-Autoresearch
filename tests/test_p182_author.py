import unittest
import numpy as np
import pandas as pd
from researchlab.p182_author import pairs,slope

class AuthorEffectTests(unittest.TestCase):
    def test_lag_slope_and_calendar(self):
        r=np.random.default_rng(182);x=r.normal(size=100);y=np.r_[0,.01-.03*x[:-1]]
        p=pd.DataFrame({'Skvw':x,'MKT':y},index=pd.period_range('2000-01',periods=100,freq='M'));s=pairs(p)
        self.assertEqual(str(s.index[0]),'2000-02');self.assertAlmostEqual(float(slope(s.x.to_numpy(),s.y.to_numpy())),-.03)
        with self.assertRaises(ValueError):pairs(p.drop(p.index[10]))
        p.iloc[10,0]=np.nan
        with self.assertRaises(ValueError):pairs(p)
    def test_batched_slopes(self):
        r=np.random.default_rng(1);x=r.normal(size=(20,50));y=r.normal(size=(20,50));b=slope(x,y)
        for i in range(20):self.assertAlmostEqual(b[i],np.linalg.lstsq(np.column_stack([np.ones(50),x[i]]),y[i],rcond=None)[0][1])

if __name__=='__main__':unittest.main()
