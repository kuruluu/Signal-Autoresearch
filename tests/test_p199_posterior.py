import unittest
import numpy as np
from scipy.integrate import quad
from scipy.special import gammaln
from numpy.polynomial.legendre import leggauss
from researchlab.p199_posterior import setup,log_density,admissible,batch
import pandas as pd
from researchlab.p199_forecast import forecast_one,prepare


class PosteriorTests(unittest.TestCase):
    def test_forecast_history_and_target_timing(self):
        dates=pd.period_range('1926-01','2010-12',freq='M');n=len(dates)
        f=pd.DataFrame({'Date':[p.year*100+p.month for p in dates],'12-month moving sum of dividends':np.arange(n)+1.,'S&P 500 index':100.,'CRSP value-weighted S&P 500 return':.02,'Risk-free rate':.001})
        a=prepare(f);self.assertAlmostEqual(a.x.iloc[0],np.log(12/100))
        self.assertAlmostEqual(a.y.iloc[0],.019)
        def reference(y,x,current,code):
            self.assertEqual(len(y),240);self.assertEqual(code,194701)
            self.assertAlmostEqual(current,a.x.iloc[240])
            return np.array([y.mean(),y.mean()]),np.array([10000,10000]),np.array([0,0])
        r=forecast_one(a,240,reference);self.assertEqual(r['month'],'1947-01')
        changed=a.copy();changed.iloc[241:]=100
        self.assertEqual(forecast_one(changed,240,reference),r)

    def test_integrated_precision_and_endpoint_constraint(self):
        rng=np.random.default_rng(199);x=np.linspace(-1,1,15);y=.03+.01*x+rng.normal(0,.04,15);s=setup(y,x)
        points=np.array([[.01,.02],[.025,-.01]])
        # Direct integration of Gamma kernel in log-precision coordinates.
        a=(s['prior_df']+len(y))/2;values=[]
        for theta in points:
            residual=y-theta[0]-theta[1]*x;rate=(s['prior_df']*s['sy']+sum(residual**2))/2
            mode=np.log(a/rate)
            integral=quad(lambda q:np.exp(a*q-rate*np.exp(q)-(a*mode-rate*np.exp(mode))),mode-20,mode+8,epsabs=1e-11)[0]
            prior=-.5*sum((theta-s['b0'])**2/s['prior_variance'])
            values.append(np.log(integral)+a*mode-rate*np.exp(mode)+prior)
        actual=log_density(points,s)
        self.assertAlmostEqual(actual[0]-actual[1],values[0]-values[1],places=10)
        theta=np.array([[.01,.01],[.01,-.01],[.02,0]])
        np.testing.assert_array_equal(admissible(theta,[-1,1],2),[True,False,True])

    def test_independent_quadrature_and_batch_accuracy(self):
        rng=np.random.default_rng(41);x=np.linspace(-1,1,40);y=.04+.015*x+rng.normal(0,.05,40);s=setup(y,x);current=.6
        # Independent deterministic 2D Gauss-Legendre integral in OLS coordinates.
        nodes,w=leggauss(200);g1,g2=np.meshgrid(nodes*10,nodes*10);ww=np.outer(w,w).ravel()*100
        q=np.c_[g1.ravel(),g2.ravel()];L=np.linalg.cholesky(s['proposal_scale']);theta=s['ols']+q@L.T
        logp=log_density(theta,s);density=np.exp(logp-logp.max())*ww
        forecast=theta[:,0]+theta[:,1]*current
        a=float(density@forecast/density.sum())
        b=batch(s,x,current,41,draws=131072)
        self.assertLess(abs(b[0,0]-a),.0003)
        self.assertGreater(b[0,1],5000)
        mask=(theta[:,0]+theta[:,1]*min(x.min(),current)>=0)&(theta[:,0]+theta[:,1]*max(x.max(),current)>=0)
        ep=float(density[mask]@forecast[mask]/density[mask].sum())
        self.assertLess(abs(b[1,0]-ep),.0004)
        self.assertGreater(b[1,1],5000)
        # Known Gaussian normal-normal coefficient posterior with fixed precision.
        z=np.c_[np.ones(len(x)),x];precision=1/s['sy'];invprior=np.diag(1/s['prior_variance'])
        cov=np.linalg.inv(invprior+precision*z.T@z);mean=cov@(invprior@s['b0']+precision*z.T@y)
        lp=-.5*np.sum((theta-s['b0'])**2/s['prior_variance'],1)-precision/2*np.sum((y[:,None]-theta[:,0]-x[:,None]*theta[:,1])**2,0)
        weights=np.exp(lp-lp.max())*ww
        np.testing.assert_allclose((weights[:,None]*theta).sum(0)/weights.sum(),mean,atol=1e-8)


if __name__=='__main__':unittest.main()
