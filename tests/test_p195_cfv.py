import unittest
import numpy as np
import pandas as pd
from researchlab.p195_cfv import causal_monthly,betas,pc_share,forecast,daily_section


class CFVTests(unittest.TestCase):
    def test_beta_retains_intercept_and_prior_only_month(self):
        idx=pd.bdate_range('1999-01-01',periods=850);rng=np.random.default_rng(195)
        m=pd.Series(rng.normal(0,.01,len(idx)),index=idx)
        alpha=np.arange(1,11)*.001
        industry=pd.DataFrame(2*m.to_numpy()[:,None]+alpha,index=idx)
        np.testing.assert_allclose(betas(industry.iloc[:252].to_numpy(),m.iloc[:252].to_numpy()),2,atol=1e-12)
        p=causal_monthly(industry,m,'2001-01');n=(idx.to_period('M')==pd.Period('2001-01',freq='M')).sum()
        self.assertAlmostEqual(p.loc['2001-01','cfv'],np.log(np.sqrt(n)*alpha.mean()))
        changed=industry.copy();changed.loc[changed.index>'2001-06-30']+=100
        q=causal_monthly(changed,m,'2001-01');pd.testing.assert_frame_equal(p.loc[:'2001-06'],q.loc[:'2001-06'])

    def test_perfect_commonality_and_forecast_embargo(self):
        rng=np.random.default_rng(196);a=np.outer(np.arange(1,101),np.arange(1,11))
        self.assertAlmostEqual(pc_share(a),1)
        idx=pd.period_range('1928-01',periods=320,freq='M');p=pd.DataFrame(rng.normal(size=(320,2)),index=idx,columns=['cfv','market_vol'])
        x=forecast(p);cut=idx[280];q=p.copy();q.loc[q.index>cut]+=999;y=forecast(q)
        np.testing.assert_allclose(x.loc[:cut+1,['baseline','expanded']],y.loc[:cut+1,['baseline','expanded']])
        design=np.c_[np.ones(280),p.market_vol.iloc[:280],p.cfv.iloc[:280]]
        b=np.linalg.lstsq(design,p.market_vol.iloc[1:281],rcond=None)[0]
        self.assertAlmostEqual(x.loc[cut+1,'expanded'],np.array([1,p.market_vol.loc[cut],p.cfv.loc[cut]])@b)

    def test_missing_code_rejected(self):
        with self.assertRaises(ValueError):daily_section('date,x\n20000103,-99.99\n')


if __name__=='__main__':unittest.main()
