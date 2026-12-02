import unittest
import numpy as np
import pandas as pd
from researchlab.p197_momentum import deciles,features,dynamic,sharpe


class MomentumTests(unittest.TestCase):
    def test_parser(self):
        s='\n'.join(f'20000131 {j} {j/1000} 10 20' for j in range(1,11))
        a=deciles(s.encode());self.assertEqual(len(a),1);self.assertAlmostEqual(a.iloc[0,0],.001)
        with self.assertRaises(ValueError):deciles((s+'\n'+s.splitlines()[0]).encode())
        with self.assertRaises(ValueError):deciles('\n'.join(s.splitlines()[:-1]).encode())

    def test_prior_features_weights_reference(self):
        rng=np.random.default_rng(197)
        dates=pd.bdate_range('2000-01-03','2004-12-31')
        market=pd.Series(rng.normal(0,.01,len(dates)),index=dates)
        wday=pd.Series(rng.normal(.001,.02,len(dates)),index=dates)
        months=pd.period_range('2000-01','2004-12',freq='M')
        mm=pd.Series(-.01,index=months);wm=pd.Series(rng.normal(.01,.06,len(months)),index=months)
        f=features(wm,wday,mm,market,first='2002-01')
        before=market.loc[:'2001-12-31'].iloc[-126:]
        self.assertAlmostEqual(f.x.iloc[0],sum((before-before.mean())**2)/125*252)
        g=dynamic(f)
        for k in [1,10,30]:
            x=f.x.iloc[:k].to_numpy();y=f.wml.iloc[:k].to_numpy()
            slope=((x-x.mean())*(y-y.mean())).sum()/((x-x.mean())**2).sum() if k>1 else 0
            mu=y.mean()+slope*(f.x.iloc[k]-x.mean())
            self.assertAlmostEqual(g.w_dynamic.iloc[k-1],mu/f.variance.iloc[k],places=10)
        wm2=wm.copy();wm2.loc['2004-01':]=10
        d2=wday.copy();d2.loc['2004-01-01':]=.4
        m2=market.copy();m2.loc['2004-01-01':]=.3
        altered=features(wm2,d2,mm,m2,first='2002-01')
        pd.testing.assert_frame_equal(dynamic(altered).loc[:'2003-12'],g.loc[:'2003-12'])
        a=np.array([.01,-.02,.04,.03]);expected=a.mean()/np.sqrt(((a-a.mean())**2).sum()/3)*np.sqrt(12)
        self.assertAlmostEqual(float(sharpe(a)),expected)
        self.assertAlmostEqual(float(sharpe(a*7)),expected)


if __name__=='__main__':unittest.main()
