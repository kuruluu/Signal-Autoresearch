import hashlib,json
from pathlib import Path
import numpy as np
from .reality_check import stationary_indices


def wilson(k,n):
    p=k/n;z=1.959963984540054;d=1+z*z/n
    c=(p+z*z/(2*n))/d;h=z*np.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return [float(c-h),float(c+h)]


def simulate(n,datasets,paths,seed):
    rng=np.random.default_rng(seed);noise=rng.normal(size=(datasets,n+200,2))
    noise[:,:,1]=.8*noise[:,:,0]+.6*noise[:,:,1]
    x=np.zeros_like(noise)
    x[:,0]=noise[:,0]
    for t in range(1,n+200):x[:,t]=.3*x[:,t-1]+np.sqrt(1-.3**2)*noise[:,t]
    x=x[:,200:];bounds={}
    for block in [3,12,24]:
        ix=stationary_indices(n,paths,1/block,rng)
        counts=np.zeros((paths,n))
        for row in range(paths):counts[row]=np.bincount(ix[row],minlength=n)/n
        # Each row is an independently generated dataset conditional on fixed bank.
        draws=np.stack([x[:,:,j]@counts.T for j in range(2)],axis=-1)
        bounds[block]=np.quantile(draws,.0125,axis=1)
    results=[]
    for effect in [0,.1,.2]:
        gates={b:(a+effect>0).all(1) for b,a in bounds.items()}
        primary=gates[12];allblocks=np.logical_and.reduce(list(gates.values()))
        for name,g in [('primary12',primary),('all_blocks_AND',allblocks)]:
            results.append({'n':n,'effect_SD':effect,'method':name,'rejection_rate':float(g.mean()),'wilson95':wilson(int(g.sum()),datasets)})
    return results


def main():
    root=Path(__file__).resolve().parents[1];out=root/'research/replication_first/method_calibration_001'
    if (out/'analysis_freeze.json').exists():raise ValueError('Preserve frozen calibration')
    paths=['researchlab/method_calibration.py','researchlab/reality_check.py','research/replication_first/method_calibration_001/registration.json']
    with (out/'analysis_freeze.json').open('x') as f:json.dump({'hashes':{p:hashlib.sha256((root/p).read_bytes()).hexdigest() for p in paths}},f,indent=2)
    result={'conditional_bootstrap_bank':True,'rows':[]}
    for n in [36,72,240]:
        result['rows']+=simulate(n,1000,1999,316001+n)
        print('Completed synthetic calibration n='+str(n),flush=True)
    with (out/'results.json').open('x') as f:json.dump(result,f,indent=2)
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()
