import unittest
import numpy as np
import pandas as pd
from researchlab.p187_disagreement import effect_pairs


class DisagreementTests(unittest.TestCase):
    def test_36month_label_and_endpoint(self):
        idx=pd.period_range('2000-01',periods=120,freq='M')
        x=pd.Series(np.arange(120,dtype=float),index=idx)
        y=pd.Series(np.arange(120,dtype=float)/100,index=idx)
        p=effect_pairs(x,y,36,'2000-01','2009-12')
        self.assertEqual(len(p),84)
        self.assertAlmostEqual(p.iloc[0].y,y.iloc[1:37].sum())
        self.assertEqual(p.index[-1]+36,idx[-1])
        altered=y.copy();altered.iloc[0]=999
        self.assertEqual(effect_pairs(x,altered,36,'2000-01','2009-12').iloc[0].y,p.iloc[0].y)

    def test_missing_calendar_and_label_rejected(self):
        idx=pd.period_range('2000-01',periods=60,freq='M')
        x=pd.Series(np.arange(60,dtype=float),index=idx)
        with self.assertRaises(ValueError):effect_pairs(x.drop(idx[2]),x,12,'2000-01','2004-12')
        with self.assertRaises(ValueError):effect_pairs(x,x.iloc[:-1],12,'2000-01','2004-12')


if __name__=='__main__':unittest.main()
