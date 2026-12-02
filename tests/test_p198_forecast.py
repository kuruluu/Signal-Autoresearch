import unittest
import numpy as np
import pandas as pd
from researchlab.p198_forecast import forecasts,prepare
from researchlab.p198_industry import INDUSTRIES


class ForecastTests(unittest.TestCase):
    def test_independent_forecast_and_future_invariance(self):
        rng=np.random.default_rng(198101);idx=pd.period_range('1972-02',periods=145,freq='M')
        c=pd.DataFrame(rng.normal(size=(145,5)),index=idx);z=pd.DataFrame(rng.normal(size=(145,34)),index=idx);y=pd.Series(rng.normal(size=145),index=idx)
        out=forecasts(y,c,z)
        for i in [120,130,144]:
            x=np.column_stack([np.ones(i),c.iloc[:i]]);b=np.linalg.solve(x.T@x,x.T@y.iloc[:i]);now=np.r_[1,c.iloc[i]]
            self.assertAlmostEqual(out.controls.iloc[i-120],now@b)
            preds=[]
            for j in range(34):
                xx=np.column_stack([x,z.iloc[:i,j]]);bb=np.linalg.solve(xx.T@xx,xx.T@y.iloc[:i]);preds.append(np.r_[now,z.iloc[i,j]]@bb)
            self.assertAlmostEqual(out.ensemble.iloc[i-120],sum(preds)/34)
            self.assertAlmostEqual(out['mean'].iloc[i-120],sum(y.iloc[:i])/i)
        y2=y.copy();y2.iloc[135:]=999;z2=z.copy();z2.iloc[135:]=777
        pd.testing.assert_frame_equal(forecasts(y2,c,z2).iloc[:15],out.iloc[:15])

    def test_exact_feature_months(self):
        idx=pd.period_range('1946-01','2013-12',freq='M');n=len(idx);v=np.arange(n)/1000
        f=pd.DataFrame({'Year':idx.year,'Month':idx.month,'vwretd':v,'tbl_monthly':.001,'infl':v,'DSPR':v,'DP':v,'mktvol':v,**{k:v for k in INDUSTRIES+['Rlest']}})
        y,c,z=prepare(f);k=313
        self.assertEqual(str(y.index[0]),'1972-02')
        self.assertAlmostEqual(y.iloc[0],v[k]-.001)
        self.assertAlmostEqual(c.iloc[0,0],v[k-1]-.001)
        self.assertAlmostEqual(c.iloc[0,1],v[k-2])
        self.assertAlmostEqual(z.iloc[0,-1],v[k-1]-.001)


if __name__=='__main__':unittest.main()
