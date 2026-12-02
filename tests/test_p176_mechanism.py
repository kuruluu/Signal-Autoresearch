import unittest
import numpy as np
import pandas as pd
from researchlab.p176_mechanism import FACTORS,estimate,evaluate

def synthetic():
    rng=np.random.default_rng(176)
    a=rng.normal(0,.02,(100,6));a-=a.mean(axis=0)
    # Orthogonal nonmarket factor, allowing exact univariate market beta.
    a[:,1]-=a[:,0]*(a[:,0]@a[:,1])/(a[:,0]@a[:,0])
    p=pd.DataFrame(a,columns=FACTORS,index=pd.period_range('2000-01',periods=100,freq='M'))
    p['RF']=.001;p['BRK']=.001+.008+.7*a[:,0]+.5*a[:,1]
    return p

class MechanismTests(unittest.TestCase):
    def test_known_exposure_no_intercept_traded(self):
        p=synthetic();b,w=estimate(p)
        self.assertAlmostEqual(b,.7)
        np.testing.assert_allclose(w,[0,.5,0,0,0,0],atol=1e-12)
        self.assertAlmostEqual(float((p[FACTORS].to_numpy()@w).mean()),0,places=12)
    def test_future_invariance_and_first_target(self):
        p=synthetic();a=evaluate(p)
        self.assertEqual(a.index[0],p.index[60]);self.assertEqual(a.iloc[0].training_end,str(p.index[59]))
        q=p.copy();q.loc[q.index[70]:,FACTORS]=q.loc[q.index[70]:,FACTORS]*4
        q.loc[q.index[70]:,'BRK']+=.2
        b=evaluate(q)
        np.testing.assert_allclose(a.iloc[:11][['beta']+['w_'+f for f in FACTORS]],b.iloc[:11][['beta']+['w_'+f for f in FACTORS]])
        self.assertAlmostEqual(a.iloc[0].incremental,a.iloc[0].strategy-a.iloc[0].control)
    def test_reject_invalid_calendar_and_growth(self):
        p=synthetic()
        with self.assertRaises(ValueError):evaluate(p.drop(p.index[12]))
        p.iloc[0,p.columns.get_loc('BRK')]=-1
        with self.assertRaises(ValueError):evaluate(p)

if __name__=='__main__':unittest.main()
