import unittest
import numpy as np
import pandas as pd
from researchlab.p185_dispersion import forward_target, forecasts


class VPTimingTests(unittest.TestCase):
    def test_all_registered_horizons_known_forecasts_and_embargo(self):
        idx=pd.period_range('1990-01',periods=330,freq='M')
        rng=np.random.default_rng(188)
        x=pd.Series(rng.normal(size=len(idx)),index=idx)
        y=pd.Series(rng.normal(size=len(idx)),index=idx)
        for h in [1,3,12]:
            target=forward_target(y,h)
            p=forecasts(x,y,h,training_formation='1990-01')
            cut=idx[280];j=280-h+1
            xx=x.iloc[:j].to_numpy();yy=target.iloc[:j].to_numpy()
            beta=np.linalg.lstsq(np.column_stack([np.ones(j),xx]),yy,rcond=None)[0]
            self.assertAlmostEqual(p.loc[cut,'forecast'],beta[0]+beta[1]*x.loc[cut])
            self.assertAlmostEqual(p.loc[cut,'mean'],yy.mean())
            self.assertEqual(p.loc[cut,'last_training_end'],str(cut))
            self.assertEqual(p.loc[cut,'training_n'],j)
            later=y.copy();later.loc[later.index>cut]=999
            q=forecasts(x,later,h,training_formation='1990-01')
            np.testing.assert_allclose(p.loc[:cut,['forecast','mean']],q.loc[:cut,['forecast','mean']])


if __name__=='__main__':unittest.main()
