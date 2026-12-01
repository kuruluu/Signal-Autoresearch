import unittest
import pandas as pd
from researchlab.p131_january import annual

class HoldingReturns(unittest.TestCase):
    def frame(self):
        return pd.DataFrame({'vwretd':[.01]*12,'rf':[.005]*12},index=pd.date_range('2000-01-31',periods=12,freq='ME'))
    def test_separate_compounding_and_january_exclusion(self):
        f=self.frame();a=annual(f).iloc[0]
        self.assertAlmostEqual(a.target,1.01**11-1.005**11)
        f.iloc[0,0]=-.5;b=annual(f).iloc[0]
        self.assertAlmostEqual(a.target,b.target);self.assertLess(b.jan_excess,0)
    def test_missing_month_rejected(self):
        with self.assertRaises(ValueError):annual(self.frame().iloc[1:])
    def test_missing_rf_rejected(self):
        f=self.frame();f.iloc[3,1]=float('nan')
        with self.assertRaises(ValueError):annual(f)

if __name__=='__main__':unittest.main()
