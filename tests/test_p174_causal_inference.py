import unittest
import numpy as np
import pandas as pd
from researchlab.p174_causal_run import resampled_paths,month_groups,daily_returns,metrics
from researchlab.p174_causal import simulate


class RiskParityInference(unittest.TestCase):
    def test_intra_month_crash_not_hidden_by_positive_month(self):
        groups=np.array([[[-.5,0],[1.2,0]]])
        cagr,dd=resampled_paths(groups,np.array([[0]]))
        self.assertAlmostEqual(dd[0,0],.5)
        self.assertAlmostEqual(cagr[0,0],1.1**12-1)
        self.assertEqual(dd[0,1],0)

    def test_resampling_keeps_pair_and_initial_peak(self):
        groups=np.array([[[-.1,-.1]],[[.2,.2]]])
        indices=np.array([[0,1],[1,0],[0,0]])
        cagr,dd=resampled_paths(groups,indices)
        np.testing.assert_array_equal(cagr[:,0],cagr[:,1])
        np.testing.assert_array_equal(dd[:,0],dd[:,1])
        self.assertAlmostEqual(dd[-1,0],.19)
        with self.assertRaises(ValueError):resampled_paths(groups,np.array([[2,0]]))

    def test_first_and_terminal_costs_enter_growth_and_drawdown(self):
        dates=pd.to_datetime(['2020-01-02','2020-01-03']);bars=pd.DataFrame(100.,index=dates,columns=['SPY','IEF'])
        ledger,_,breaches=simulate(bars,bars,{pd.Period('2020-01'):[.6,.4]})
        r=daily_returns(ledger)
        self.assertAlmostEqual(np.prod(1+r),ledger.equity.iloc[-1]/10000)
        summary=metrics(ledger,breaches)
        self.assertAlmostEqual(summary['daily_max_drawdown'],ledger.fees.sum()/10000)
        groups,_=month_groups(pd.DataFrame({'a':r,'b':r}))
        _,dd=resampled_paths(groups,np.array([[0]]))
        self.assertAlmostEqual(dd[0,0],summary['daily_max_drawdown'])

if __name__=='__main__':unittest.main()
