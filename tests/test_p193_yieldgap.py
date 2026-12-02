import unittest
import numpy as np
import pandas as pd
from researchlab.p193_yieldgap import forecast


class YieldGapTests(unittest.TestCase):
    def test_complete_label_cohort_known_ols_and_future_invariance(self):
        idx=pd.period_range('1953-04',periods=200,freq='M');rng=np.random.default_rng(193)
        c=pd.DataFrame(rng.normal(size=(200,200)),index=idx,columns=idx);y=pd.Series(rng.normal(size=200),index=idx)
        for h in [1,3,12]:
            p=forecast(c,y,h,str(idx[135]));t=idx[170];n=170-h+1
            xx=c.loc[idx[:n],t].to_numpy();yy=np.array([y.iloc[j+1:j+h+1].sum() for j in range(n)])
            a,b=np.linalg.lstsq(np.c_[np.ones(n),xx],yy,rcond=None)[0]
            self.assertAlmostEqual(p.loc[t,'forecast'],a+b*c.loc[t,t]);self.assertAlmostEqual(p.loc[t,'mean'],yy.mean())
            self.assertEqual(p.loc[t,'last_training_end'],str(t))
            altered=c.copy();altered.loc[:,altered.columns>t]+=100;z=y.copy();z.loc[z.index>t]+=100
            q=forecast(altered,z,h,str(idx[135]));np.testing.assert_allclose(p.loc[:t,['forecast','mean']],q.loc[:t,['forecast','mean']])


if __name__=='__main__':unittest.main()
