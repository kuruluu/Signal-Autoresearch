import unittest
import numpy as np
import pandas as pd
from researchlab.p12_industry import portfolio

class IndustryCohorts(unittest.TestCase):
    def frame(self):
        return pd.DataFrame({'A':[.1]*16,'B':[0]*16,'C':[-.1]*16},index=pd.period_range('2000-01',periods=16,freq='M'))
    def test_full_six_cohorts_and_equal_legs(self):
        z,s=portfolio(self.frame(),1)
        self.assertEqual(z.index[0],pd.Period('2000-12'));self.assertAlmostEqual(z.spread.iloc[0],.2)
        self.assertEqual(s[0]['formation_end'],'2000-06');self.assertEqual(s[0]['first_holding'],'2000-07')
    def test_current_return_not_used_for_current_rank(self):
        f=self.frame();_,a=portfolio(f,1);f.iloc[6]=[-.9,0,.9];_,b=portfolio(f,1)
        self.assertEqual(a[0],b[0])
    def test_six_distinct_cohorts_not_latest_only(self):
        f=self.frame();f.iloc[6:11]=[-.2,0,.2]
        z,s=portfolio(f,1);today=f.iloc[11]
        expected=np.mean([today[v['long']].mean()-today[v['short']].mean() for v in s[:6]])
        self.assertAlmostEqual(z.spread.iloc[0],expected);self.assertNotAlmostEqual(z.spread.iloc[0],today[s[5]['long']].mean()-today[s[5]['short']].mean())
    def test_missing_month_rejected(self):
        with self.assertRaises(ValueError):portfolio(self.frame().drop(pd.Period('2000-04')),1)

if __name__=='__main__':unittest.main()
