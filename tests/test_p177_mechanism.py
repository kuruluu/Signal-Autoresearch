import unittest
import numpy as np
import pandas as pd
from researchlab.p177_mechanism import prepare,fit,evaluate

def sample():
    r=np.random.default_rng(177)
    p=pd.DataFrame(r.normal(0,.02,(150,5)),columns=['SMB','MKT','HMLFF','UMD','QMJ'],index=pd.period_range('1957-06',periods=150,freq='M'))
    lag=p.MKT.shift(1).fillna(0)
    p.SMB=.003+.2*p.MKT+.3*lag+.1*p.HMLFF-.2*p.UMD-.8*p.QMJ
    return p

class QualityHedgeTests(unittest.TestCase):
    def test_known_loading_sign_and_lag(self):
        p=prepare(sample());np.testing.assert_allclose(p.lagMKT.iloc[1:],p.MKT.iloc[:-1])
        c=fit(p.iloc[1:61]);np.testing.assert_allclose(c,[.003,.2,.3,.1,-.2,-.8],atol=1e-12)
        s=evaluate(p);self.assertEqual(str(s.index[0]),'1962-07')
        self.assertAlmostEqual(s.iloc[0].hedge_weight,.8)
        self.assertAlmostEqual(s.iloc[0].strategy,s.iloc[0].control+.8*p.loc[s.index[0],'QMJ'])
    def test_future_invariance_and_rolling_window(self):
        p=sample();a=evaluate(prepare(p));q=p.copy();q.iloc[100:]*=7;b=evaluate(prepare(q))
        np.testing.assert_allclose(a.q.iloc[:40],b.q.iloc[:40])
        self.assertEqual(a.iloc[1].training_start,'1957-08');self.assertEqual(a.iloc[1].training_end,'1962-07')
    def test_invalid_inputs(self):
        p=sample()
        with self.assertRaises(ValueError):prepare(p.drop(p.index[20]))
        p.iloc[2,1]=np.nan
        with self.assertRaises(ValueError):prepare(p)

if __name__=='__main__':unittest.main()
