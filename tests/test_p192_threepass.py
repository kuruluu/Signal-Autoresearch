import unittest
import numpy as np
from researchlab.p192_threepass import formation


def reference(v,r,i,h):
    v=v[:i+1].copy();v=v[:,np.isfinite(v).sum(0)>=.8*(i+1)]
    v=v/np.nanstd(v,axis=0,ddof=1);m=i-h+2
    phi=[]
    for j in range(v.shape[1]):
        y=v[:m-1,j];x=r[1:m];ok=np.isfinite(y)&np.isfinite(x)
        phi.append(np.linalg.lstsq(np.c_[np.ones(ok.sum()),x[ok]],y[ok],rcond=None)[0][1])
    phi=np.array(phi);phi/=np.std(phi,ddof=0);f=[]
    for row in v:
        ok=np.isfinite(row)
        f.append(np.linalg.lstsq(np.c_[np.ones(ok.sum()),phi[ok]],row[ok],rcond=None)[0][1] if ok.sum()>=6 else np.nan)
    f=np.array(f);ok=np.isfinite(f[:m-1])
    beta=np.linalg.lstsq(np.c_[np.ones(ok.sum()),f[:m-1][ok]],r[1:m][ok],rcond=None)[0]
    return beta[0]+beta[1]*f[-1]


class ThreePassTests(unittest.TestCase):
    def test_missing_coverage_and_independent_threepass_reference(self):
        rng=np.random.default_rng(192);v=rng.normal(size=(180,12));r=rng.normal(size=180)
        v[::7,0]=np.nan;v[:70,1]=np.nan
        for h in [1,12]:
            result=formation(v,r,150,h)
            self.assertEqual(result['retained'],11)
            self.assertAlmostEqual(result['forecast'],reference(v,r,150,h),places=11)
            self.assertEqual(result['last_training_end'],150)
            m=150-h+2
            self.assertAlmostEqual(result['mean'],r[:m].mean())

    def test_future_returns_features_and_incomplete_annual_labels(self):
        rng=np.random.default_rng(193);v=rng.normal(size=(180,10));monthly=rng.normal(size=191)
        def labels(y,h):return np.array([y[j:j+h].sum() for j in range(180)])
        for h in [1,12]:
            a=formation(v,labels(monthly,h),150,h)
            changed=v.copy();changed[151:]+=999
            y=monthly.copy();y[151:]+=999
            b=formation(changed,labels(y,h),150,h)
            self.assertAlmostEqual(a['forecast'],b['forecast'])
            self.assertAlmostEqual(a['mean'],b['mean'])
        with self.assertRaises(ValueError):formation(v,labels(monthly,12),70,12)


if __name__=='__main__':unittest.main()
