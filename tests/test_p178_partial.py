import unittest
import numpy as np
import pandas as pd
from researchlab.p178_partial import spread

class DailySpreadTests(unittest.TestCase):
    def sample(self):
        ix=pd.bdate_range('2007-01-25',periods=5);pairs=[['L'+str(i),'H'+str(i)] for i in range(6)]
        p=pd.DataFrame(index=ix);rf=pd.Series([0,.001,.002,.001,0],index=ix)
        low=np.array([0,.02,-.01,.03,-.02])
        for a,b in pairs:p[a]=100*np.cumprod(1+low);p[b]=100*np.cumprod(1+2*low-rf.to_numpy())
        return p,rf,pairs
    def test_perfect_replica_and_equalweights(self):
        p,rf,pairs=self.sample();s=spread(p,rf,pairs);np.testing.assert_allclose(s,0,atol=1e-15)
        p.loc[p.index[-1],pairs[0][0]]*=1.01
        s=spread(p,rf,pairs)
        self.assertAlmostEqual(s['aggregate'].iloc[-1],s.iloc[-1,:6].mean())
    def test_reset_not_buyhold_and_no_future(self):
        p,rf,pairs=self.sample();a,b=pairs[0]
        s=spread(p,rf,pairs)
        self.assertGreater(abs(p[a].iloc[-1]/100-1-.5*(p[b].iloc[-1]/100-1)),1e-6)
        q=p.copy();q.iloc[-1]*=2
        np.testing.assert_allclose(spread(q,rf,pairs).iloc[:-1],s.iloc[:-1])
    def test_missing_invalid(self):
        p,rf,pairs=self.sample()
        with self.assertRaises(ValueError):spread(p.drop(p.index[2]),rf,pairs)
        p.iloc[1,0]=np.nan
        with self.assertRaises(ValueError):spread(p,rf,pairs)

if __name__=='__main__':unittest.main()
