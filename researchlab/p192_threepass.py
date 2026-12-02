"""Original Kelly-Pruitt three-pass algorithm, one formation at a time."""
import numpy as np


def ols(y, x):
    mask=np.isfinite(y)&np.isfinite(x)
    if mask.sum()<2:raise ValueError('Insufficient OLS observations')
    design=np.column_stack([np.ones(mask.sum()),x[mask]])
    if np.linalg.matrix_rank(design)!=2:raise ValueError('Unidentified OLS')
    return np.linalg.lstsq(design,y[mask],rcond=None)[0],mask


def formation(v, labels, i, horizon):
    if horizon not in (1,12):raise ValueError('Unregistered horizon')
    # label[j] covers monthly returns j through j+K-1.
    m=i-horizon+2
    if m<61:raise ValueError('Original minimum 61 matured returns')
    a=np.asarray(v[:i+1],float)
    keep=np.isfinite(a).sum(0)>=.8*(i+1)
    a=a[:,keep]
    if a.shape[1]<6:raise ValueError('Too few retained portfolios')
    scale=np.nanstd(a,axis=0,ddof=1)
    if not np.isfinite(scale).all() or (scale<=0).any():raise ValueError('Invalid scale')
    a=a/scale
    y=np.asarray(labels[:m],float)
    if not np.isfinite(y).all():raise ValueError('Missing matured returns')
    # First pass: dependent variable is lagged V, regressor is target R.
    phi=np.array([ols(a[:m-1,j],y[1:])[0][1] for j in range(a.shape[1])])
    normalizer=np.std(phi,ddof=0)
    if not np.isfinite(normalizer) or normalizer<=0:raise ValueError('Invalid Phi')
    phi=phi/normalizer
    # Cross-sectional OLS with row-specific missing portfolios and intercept.
    valid=np.isfinite(a);count=valid.sum(1)
    meanphi=np.where(valid,phi,0).sum(1)/count
    centered=np.where(valid,phi-meanphi[:,None],0)
    numerator=(centered*np.where(valid,a,0)).sum(1)
    denominator=(centered*centered).sum(1)
    factor=np.full(len(a),np.nan)
    eligible=(count>=6)&(denominator>0)
    factor[eligible]=numerator[eligible]/denominator[eligible]
    beta,mask=ols(y[1:],factor[:m-1])
    if not np.isfinite(factor[i]):raise ValueError('Current factor unavailable')
    return {'forecast':float(beta[0]+beta[1]*factor[i]),
            'mean':float(y.mean()),'matched_mean':float(y[1:][mask].mean()),
            'retained':int(keep.sum()),'matured_labels':m,
            'last_training_end':m-1+horizon-1,'thirdpass_pairs':int(mask.sum())}
