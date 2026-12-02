import unittest
import numpy as np
import pandas as pd
from researchlab.p186_orders import pairs


class OrdersTests(unittest.TestCase):
    def test_release_lag_and_complete_horizons(self):
        idx = pd.period_range('2000-01', periods=36, freq='M')
        x = pd.Series(np.arange(36, dtype=float), index=idx)
        y = pd.Series(np.arange(36, dtype=float)/100, index=idx)
        p = pairs(x, y, 3, '2002-12')
        self.assertEqual(p.index[0], pd.Period('2000-02', freq='M'))
        self.assertEqual(p.iloc[0].x, 0)
        self.assertAlmostEqual(p.iloc[0].y, .02+.03+.04)
        self.assertEqual(p.index[-1], pd.Period('2002-09', freq='M'))
        changed = x.copy(); changed.loc['2001-02':] = 999
        q = pairs(changed, y, 3, '2002-12')
        pd.testing.assert_frame_equal(p.loc[:'2001-02'], q.loc[:'2001-02'])

    def test_gaps_and_unknown_label_rejected(self):
        idx = pd.period_range('2000-01', periods=24, freq='M')
        x = pd.Series(np.arange(24, dtype=float), index=idx)
        with self.assertRaises(ValueError):
            pairs(x.drop(idx[4]), x, 1, '2001-12')
        with self.assertRaises(ValueError):
            pairs(x, x.iloc[:-1], 1, '2001-12')


if __name__ == '__main__':
    unittest.main()
