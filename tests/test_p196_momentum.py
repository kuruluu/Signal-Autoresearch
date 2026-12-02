import unittest
import numpy as np
import pandas as pd
from researchlab.p196_momentum import cohorts, monthly
from researchlab.p195_cfv import daily_section


class MomentumTests(unittest.TestCase):
    def test_cohorts_manual_exposure_and_timing(self):
        r = np.tile(np.array([.1,.08,.04,.03,.02,.01,0,-.01,-.02,-.03]), (22,1))
        frame = pd.DataFrame(r,index=pd.period_range('2000-01',periods=22,freq='M'))
        out = cohorts(frame)
        self.assertEqual(str(out.index[0]), '2000-12')
        expected = sum(sum(w*x*(1+x)**age for w,x in [(.5,.1),(.5,.08),(-.5,-.02),(-.5,-.03)]) for age in range(6))/6
        self.assertAlmostEqual(out.drift.iloc[0], expected)
        self.assertAlmostEqual(out.reset.iloc[0], .115)
        # Independent cohort ledger verifies exits and subsequent rank changes.
        frame.iloc[12:, :] = np.linspace(-.2,.2,10)
        actual=cohorts(frame)
        reference=[]
        for t in range(11,len(frame)):
            total=np.zeros(2)
            for start in range(t-5,t+1):
                scores=(1+frame.iloc[start-6:start]).prod().to_numpy()
                order=sorted(range(10),key=lambda j:(-scores[j],j))
                for j,sign in [(j,.5) for j in order[:2]]+[(j,-.5) for j in order[-2:]]:
                    growth=float((1+frame.iloc[start:t,j]).prod())
                    total += [sign*growth*frame.iloc[t,j], sign*frame.iloc[t,j]]
            reference.append(total/6)
        np.testing.assert_allclose(actual.to_numpy(), reference, atol=1e-14)
        np.testing.assert_allclose(actual.iloc[:1], out.iloc[:1])

    def test_compounding_and_invalid_data(self):
        d=pd.DataFrame([[.1]*10,[-.1]*10],index=pd.to_datetime(['2000-01-03','2000-01-04']))
        np.testing.assert_allclose(monthly(d), -.01)
        with self.assertRaises(ValueError):
            daily_section('20000103,-99.99\n')
        d.iloc[0,0]=-1
        with self.assertRaises(ValueError):monthly(d)


if __name__=='__main__':unittest.main()
