import unittest
import numpy as np
import pandas as pd
from researchlab.p192_revised import rebuild,section


class RevisedTests(unittest.TestCase):
    def test_july_reset_missing_and_future_invariance(self):
        idx=pd.period_range('2000-07',periods=25,freq='M')
        n=pd.DataFrame(2.,index=idx,columns=range(2));cap=n*5;ratio=n*.25
        ratio.loc['2001-07',0]=np.nan
        ratio.loc['2001-07',1]=1.
        a=rebuild(n,cap,ratio)
        self.assertAlmostEqual(a.loc['2000-07',0],np.log(.5))
        self.assertTrue(a.loc['2001-07':'2002-06',0].isna().all())
        self.assertAlmostEqual(a.loc['2001-07',1],0.)
        b=cap.copy();b.loc['2002-07':]*=100
        pd.testing.assert_frame_equal(a.loc[:'2002-06'],rebuild(n,b,ratio).loc[:'2002-06'])

    def test_sentinels_and_no_later_section_leakage(self):
        row='200007,'+','.join(['-99.99']+['1']*99)
        text='Number of Firms in Portfolios\n\n,'+','.join(str(i) for i in range(100))+'\n'+row+'\n\nOther section\n200007,'+','.join(['999']*100)
        a=section(text,'Number of Firms in Portfolios')
        self.assertEqual(a.shape,(1,100));self.assertTrue(np.isnan(a.iloc[0,0]));self.assertEqual(a.iloc[0,1],1)


if __name__=='__main__':unittest.main()
