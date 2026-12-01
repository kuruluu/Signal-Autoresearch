import unittest
import pandas as pd
from researchlab.p130_momentum import targets,path

class MomentumTiming(unittest.TestCase):
    def test_twelve_month_lookback_and_ties(self):
        ix=pd.date_range('2016-01-31',periods=13,freq='ME')
        cl=pd.DataFrame({'SPY':[100]*12+[120],'EFA':[100]*12+[120],'BIL':[100]*13},index=ix)
        self.assertEqual(targets(cl),{pd.Period('2017-02'):'SPY'})
        cl.iloc[-1]=[100,100,100]
        self.assertEqual(targets(cl),{pd.Period('2017-02'):'BIL'})

    def test_switch_keeps_old_overnight_gap(self):
        ix=pd.to_datetime(['2017-02-28','2017-03-01'])
        op=pd.DataFrame({'SPY':[100,80],'EFA':[100,200],'BIL':[100,100]},index=ix)
        cl=op.copy();cl.iloc[1,1]=220
        v,f=path(op,cl,{pd.Period('2017-02'):'SPY',pd.Period('2017-03'):'EFA'})
        self.assertAlmostEqual(f[1]['opening_wealth'],8000)
        self.assertAlmostEqual(v.iloc[-1],8800)

    def test_benchmark_rebalances_after_gap(self):
        ix=pd.to_datetime(['2017-02-28','2017-03-01'])
        op=pd.DataFrame({'SPY':[100,200],'EFA':[100,100],'BIL':[100,100]},index=ix)
        cl=op.copy();cl.iloc[1,0]=220
        v,f=path(op,cl,{},'benchmark')
        self.assertAlmostEqual(f[1]['opening_wealth'],15000)
        self.assertAlmostEqual(v.iloc[-1],15750)

    def test_future_cannot_change_prior_target(self):
        ix=pd.date_range('2016-01-31',periods=15,freq='ME')
        cl=pd.DataFrame({'SPY':range(100,115),'EFA':[100]*15,'BIL':[100]*15},index=ix)
        before=targets(cl)[pd.Period('2017-02')];cl.iloc[-1,0]=1
        self.assertEqual(targets(cl)[pd.Period('2017-02')],before)

if __name__=='__main__':unittest.main()
