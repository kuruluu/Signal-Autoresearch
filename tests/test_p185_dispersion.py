import unittest
import numpy as np
import pandas as pd
from researchlab.p185_dispersion import dispersion, forward_target, forecasts, EXCLUDED


class DispersionTests(unittest.TestCase):
    def test_native_exclusions_population_and_smoothing(self):
        dates = pd.period_range('2000-01', periods=4, freq='M')
        a = np.tile(np.arange(100, dtype=float), (4, 1))
        a[:, list(EXCLUDED)] = -99.99
        a *= np.arange(1, 5)[:, None]
        # Excluded columns do not affect the statistic, including sentinels.
        a[:, list(EXCLUDED)] = -99.99
        grid = pd.DataFrame(a, index=dates)
        out = dispersion(grid)
        sd = np.std(np.delete(np.arange(100), EXCLUDED), ddof=0) / 100
        self.assertTrue(out.iloc[:2].isna().all())
        np.testing.assert_allclose(out.iloc[2:], [2 * sd, 3 * sd])
        grid.iloc[2, 0] = -99.99
        with self.assertRaises(ValueError):
            dispersion(grid)

    def test_horizon_and_mature_labels_future_invariance(self):
        index = pd.period_range('1963-06', periods=300, freq='M')
        rng = np.random.default_rng(185)
        x = pd.Series(rng.normal(size=len(index)), index=index)
        y = pd.Series(rng.normal(size=len(index)), index=index)
        h = 9
        target = forward_target(y, h)
        self.assertAlmostEqual(target.iloc[10], y.iloc[11:20].sum())
        self.assertTrue(target.iloc[-h:].isna().all())
        a = forecasts(x, y, h)
        cut = index[250]
        changed = y.copy(); changed.loc[changed.index > cut] = 1e6
        b = forecasts(x, changed, h)
        np.testing.assert_allclose(a.loc[:cut, ['forecast', 'mean']], b.loc[:cut, ['forecast', 'mean']])
        self.assertEqual(a.loc[cut, 'last_training_end'], str(cut))
        self.assertEqual(a.loc[cut, 'training_n'], 250 - h + 1)
        expected_mean = target.iloc[:250-h+1].mean()
        self.assertAlmostEqual(a.loc[cut, 'mean'], expected_mean)


if __name__ == '__main__':
    unittest.main()
