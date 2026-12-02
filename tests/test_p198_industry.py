import unittest
import numpy as np
import pandas as pd
from researchlab.p198_industry import hac,design,holm,clean


class IndustryTests(unittest.TestCase):
    def test_independent_hac(self):
        rng=np.random.default_rng(198);x=np.c_[np.ones(80),rng.normal(size=(80,2))];y=x@np.array([.1,.2,-.3])+rng.normal(size=80)
        b,t,r,c=hac(y,x);ref=np.linalg.solve(x.T@x,x.T@y);u=y-x@ref;meat=np.zeros((3,3))
        for i in range(80):
            for j in range(80):
                lag=abs(i-j)
                if lag<=12:meat+=np.outer(x[i]*u[i],x[j]*u[j])*(1-lag/13)
        inv=np.linalg.inv(x.T@x);expected=inv@meat@inv
        np.testing.assert_allclose(b,ref);np.testing.assert_allclose(c,expected,atol=1e-13)
        np.testing.assert_allclose(t,ref/np.sqrt(np.diag(expected)))
        self.assertAlmostEqual(r,1-sum(u*u)/sum((y-y.mean())**2)*79/77)
        np.testing.assert_allclose(holm([.001,.04,.03]),[.003,.06,.06])

    def test_timing_reit_and_calendar(self):
        dates=pd.period_range('1946-01','2002-12',freq='M');n=len(dates)
        f=pd.DataFrame({'Year':dates.year,'Month':dates.month,'vwretd_2005':np.arange(n)/1000,'3mtbill':.01,'Rlest':np.arange(n)/2000,'INF':0,'DSPR':0,'dpvw':0,'mkt vol':0})
        a=clean(f);y,x=design(a,'Rlest');yy,xx=design(a,'Rlest',True)
        self.assertEqual(len(y),371)
        self.assertAlmostEqual(y[0],a.loc['1972-02','vwretd_2005']-.01)
        self.assertAlmostEqual(x[0,1],a.loc['1972-01','Rlest']-.01)
        np.testing.assert_allclose(yy,y-.01);np.testing.assert_allclose(xx[:,1],x[:,1]+.01)
        f.loc[0,'Month']=2
        with self.assertRaises(ValueError):clean(f)


if __name__=='__main__':unittest.main()
