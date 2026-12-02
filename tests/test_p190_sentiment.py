import unittest
import numpy as np
import pandas as pd
from researchlab.p190_sentiment import forecast


class SentimentTests(unittest.TestCase):
    def test_changing_supervised_cohorts_and_future_invariance(self):
        idx=pd.period_range('1965-07',periods=240,freq='M')
        rng=np.random.default_rng(190)
        c=pd.DataFrame(rng.normal(size=(240,240)),index=idx,columns=idx)
        y=pd.Series(rng.normal(size=240),index=idx)
        p=forecast(c,y);i=200;t=idx[i]
        x=c.loc[idx[:i+1],t].to_numpy();yy=y.iloc[1:i+1].to_numpy()
        a,b=np.linalg.lstsq(np.column_stack([np.ones(i),x[:-1]]),yy,rcond=None)[0]
        self.assertAlmostEqual(p.loc[t+1,'forecast'],a+b*x[-1])
        self.assertAlmostEqual(p.loc[t+1,'mean'],yy.mean())
        changed=c.copy();changed.loc[:,changed.columns>t]+=100
        altered=y.copy();altered.loc[altered.index>t]=999
        q=forecast(changed,altered)
        np.testing.assert_allclose(p.loc[:t+1,['forecast','mean']],q.loc[:t+1,['forecast','mean']])

    def test_missing_cohort_does_not_fall_back_to_fullsample(self):
        idx=pd.period_range('1965-07',periods=180,freq='M');rng=np.random.default_rng(191)
        c=pd.DataFrame(rng.normal(size=(180,180)),index=idx,columns=idx)
        y=pd.Series(rng.normal(size=180),index=idx)
        c.loc[:,idx[150]]=np.nan
        with self.assertRaises(ValueError):forecast(c,y)


if __name__=='__main__':unittest.main()
