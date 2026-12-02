import numpy as np
from scipy.special import gammaln,logsumexp


def setup(y,x):
    y=np.asarray(y,float);x=np.asarray(x,float);n=len(y)
    if n<3 or y.shape!=x.shape or not np.isfinite(y).all() or not np.isfinite(x).all():raise ValueError('Invalid history')
    sy=y.var(ddof=1);sx=x.var(ddof=1)
    if min(sy,sx)<=0:raise ValueError('Degenerate prior moments')
    z=np.c_[np.ones(n),x];gram=z.T@z
    if np.linalg.matrix_rank(z)!=2:raise ValueError('Unidentified regression')
    ols=np.linalg.lstsq(z,y,rcond=None)[0];res=y-z@ols;sse=float(res@res)
    if sse<=0:raise ValueError('Degenerate residual variance')
    return dict(n=n,sy=sy,ols=ols,gram=gram,sse=sse,b0=np.array([y.mean(),0]),prior_variance=np.array([2.5**2*sy,2.5*sy/sx]),prior_df=.1*n,proposal_scale=4*sse/(n-2)*np.linalg.inv(gram))


def log_density(theta,s):
    theta=np.atleast_2d(theta);delta=theta-s['ols']
    ss=s['sse']+np.einsum('bi,ij,bj->b',delta,s['gram'],delta)
    normal=-.5*np.sum((theta-s['b0'])**2/s['prior_variance'],axis=1)
    return normal-(s['prior_df']+s['n'])/2*np.log(s['prior_df']*s['sy']+ss)


def admissible(theta,history,current):
    lo=min(float(np.min(history)),float(current));hi=max(float(np.max(history)),float(current))
    return (theta[:,0]+theta[:,1]*lo>=0)&(theta[:,0]+theta[:,1]*hi>=0)


def batch(s,history,current,seed,draws=32768):
    rng=np.random.default_rng(seed);df=6;scale=s['proposal_scale'];chol=np.linalg.cholesky(scale)
    theta=s['ols']+(rng.normal(size=(draws,2))@chol.T)/np.sqrt(rng.chisquare(df,size=draws)[:,None]/df)
    delta=theta-s['ols'];mahal=np.einsum('bi,ij,bj->b',delta,np.linalg.inv(scale),delta)
    logq=gammaln((df+2)/2)-gammaln(df/2)-np.log(df*np.pi)-.5*np.linalg.slogdet(scale)[1]-(df+2)/2*np.log1p(mahal/df)
    lw=log_density(theta,s)-logq;pred=theta[:,0]+theta[:,1]*current;ok=admissible(theta,history,current)
    out=[]
    for mask in [np.ones(draws,dtype=bool),ok]:
        if not mask.any():raise ValueError('No feasible posterior draws')
        weights=np.exp(lw[mask]-logsumexp(lw[mask]))
        out.append((float(weights@pred[mask]),float(1/(weights@weights)),float(logsumexp(lw[mask]))))
    return np.array(out)


def posterior(y,x,current,target_code):
    s=setup(y,x);b=np.array([batch(s,x,current,199001+target_code*10+k) for k in range(4)])
    # Exactly pool the self-normalized weights across equal-size batches.
    mass=np.exp(b[:,:,2]-logsumexp(b[:,:,2],axis=0))
    means=(mass*b[:,:,0]).sum(0);mcse=b[:,:,0].std(0,ddof=1)/2
    ess=1/np.sum(mass**2/b[:,:,1],axis=0)
    if (ess<5000).any() or (mcse>.0001).any():
        raise ValueError('Posterior numerical gate failed: '+str({'ESS':ess.tolist(),'MCSE':mcse.tolist()}))
    return means,ess,mcse
