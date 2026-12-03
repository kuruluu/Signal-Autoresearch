import unittest
import numpy as np
from unittest.mock import patch
from researchlab.method_calibration import simulate,wilson


class CalibrationTests(unittest.TestCase):
    def test_identity_resamples_and_nested_gates(self):
        # Every bootstrap draw uses the entire chronological sample once:
        # its lower quantile is exactly the sample mean, for every block.
        def identities(n,paths,prob,rng):return np.tile(np.arange(n),(paths,1))
        with patch('researchlab.method_calibration.stationary_indices',side_effect=identities):
            rows=simulate(8,20,9,1)
        for k in range(0,len(rows),2):self.assertEqual(rows[k]['rejection_rate'],rows[k+1]['rejection_rate'])
        with patch('researchlab.method_calibration.stationary_indices',side_effect=identities):
            self.assertEqual(rows,simulate(8,20,9,1))
        self.assertLessEqual(rows[0]['rejection_rate'],rows[2]['rejection_rate'])
        self.assertLessEqual(rows[2]['rejection_rate'],rows[4]['rejection_rate'])
        self.assertAlmostEqual(wilson(50,100)[0],.4038315304)


if __name__=='__main__':unittest.main()
