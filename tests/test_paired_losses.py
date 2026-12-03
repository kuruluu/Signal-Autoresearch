import unittest
import numpy as np
from unittest.mock import patch
from researchlab.paired_losses import summarize


class PairedTests(unittest.TestCase):
    def test_pairing_and_bonferroni_quantiles(self):
        y=np.array([1.,2.,3.]);p=np.array([0.,2.,2.]);b=np.array([[0.,2.],[0.,0.],[0.,1.]])
        ix=np.array([[0,0,0],[0,1,2],[2,2,2],[1,1,1]])
        with patch('researchlab.paired_losses.stationary_indices',return_value=ix):
            r=summarize(y,p,b,paths=4,blocks=[1],seed=1,alpha=.05,endpoints=2)
        manual=(b-y[:,None])**2-(p-y)[:,None]**2
        np.testing.assert_allclose(r['intervals'][0]['interval'],np.quantile(manual[ix].mean(1),[.0125,.9875],axis=0).T)
        np.testing.assert_allclose(r['R2OS'],1-2/np.sum((b-y[:,None])**2,axis=0))
        with self.assertRaises(ValueError):summarize(y,p,b,paths=4,blocks=[1],seed=1,alpha=.05,endpoints=1)


if __name__=='__main__':unittest.main()
