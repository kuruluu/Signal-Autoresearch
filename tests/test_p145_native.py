import unittest
import numpy as np
import pandas as pd
from researchlab.p145_native import asset_signals,aggregate
class MomentumBenchmark(unittest.TestCase):
    def test_signal_excludes_current_target_and_future(self):
        r=np.linspace(-.01,.02,30);f=np.full(30,.001)
        a=asset_signals(r,f);r[12:]=.9;f[12:]=.1;b=asset_signals(r,f)
        self.assertEqual(a.tsm_sign[11],b.tsm_sign[11]);self.assertEqual(a.tsh_sign[11],b.tsh_sign[11])
    def test_compounding_is_not_sum_of_excess(self):
        r=np.zeros(14);r[0]=.5;r[1]=-.4
        s=asset_signals(r,np.zeros(14))
        self.assertGreater(r[:12].sum(),0);self.assertLess(s.momentum[11],0);self.assertEqual(s.tsm_sign[11],-1)
    def test_zero_sign_and_prior_mean(self):
        s=asset_signals(np.zeros(15),np.zeros(15));self.assertEqual(s.tsm_sign[11],1);self.assertEqual(s.tsh_sign[11],1)
        r=np.arange(15)/100;s=asset_signals(r,np.zeros(15));self.assertAlmostEqual(s.historical[11],r[:12].mean());self.assertAlmostEqual(s.tsm[11],r[12])
    def test_common_eligibility(self):
        p=pd.DataFrame({'month':[1,1,1],'tsm':[.1,.9,np.nan],'tsh':[.2,np.nan,.8]})
        a=aggregate(p);self.assertAlmostEqual(a.tsm.iloc[0],.1);self.assertAlmostEqual(a.tsh.iloc[0],.2)
if __name__=='__main__':unittest.main()
