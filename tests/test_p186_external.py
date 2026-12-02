import unittest
import numpy as np
import pandas as pd
from researchlab.p186_external import forecast


class ExternalTests(unittest.TestCase):
    def test_release_cohort_and_target_embargo(self):
        idx = pd.period_range('1958-02', periods=300, freq='M')
        rng = np.random.default_rng(186)
        raw = rng.normal(size=len(idx))
        c = pd.DataFrame(np.tile(raw[:,None],(1,len(idx))),index=idx,columns=idx)
        y = pd.Series(rng.normal(size=len(idx)),index=idx)
        p = forecast(c,y,12,first=str(idx[260]))
        cut = idx[270]
        changed = c.copy(); changed.loc[:,changed.columns>cut-1] += 100
        z = y.copy();z.loc[z.index>cut] = 1e6
        q = forecast(changed,z,12,first=str(idx[260]))
        np.testing.assert_allclose(p.loc[:cut,['forecast','mean']],q.loc[:cut,['forecast','mean']])
        self.assertEqual(p.loc[cut,'cohort'],str(cut-1))
        self.assertEqual(p.loc[cut,'last_training_end'],str(cut))
        self.assertEqual(p.loc[cut,'training_n'],270-12)
        expected = [y.iloc[j+1:j+13].sum() for j in range(1,270-12+1)]
        self.assertAlmostEqual(p.loc[cut,'mean'],np.mean(expected))


if __name__=='__main__':
    unittest.main()
