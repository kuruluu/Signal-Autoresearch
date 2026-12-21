"""Analytic sensitivity only. No worker, market inputs or selection changes."""
from itertools import permutations
from math import sqrt, fsum
from decimal import Decimal
from statistics import NormalDist, pvariance
import json
from pathlib import Path

alpha=.05/264
normal=NormalDist()

def cutoff(draws):
    return (draws+1)//5280-1

def pass_probability(draws,p):
    p=Decimal(str(p))
    term=(1-p)**draws
    terms=[]
    for h in range(cutoff(draws)+1):
        terms.append(term)
        term*=p*(draws-h)/((1-p)*(h+1))
    return float(sum(terms))

def verify():
    a=(-2,-1,0,1,2)
    b=(-1,-2,0,2,1)
    def corr(x,y):
        return sum(i*j for i,j in zip(x,y))/10
    exact=pvariance(corr(a,t)-corr(b,t) for t in permutations(a))
    assert abs(exact-2*(1-corr(a,b))/4)<1e-14
    for n in (20000,200000,2000000):
        h=cutoff(n)
        assert 264*(h+1)/(n+1)<=.05<264*(h+2)/(n+1)
    assert 0<pass_probability(2000000,2*alpha)<1e-40
    assert abs(pass_probability(5279,.001)-.999**5279)<1e-12

def sensitivity(r,rho,n=170):
    scale=1+2*fsum((1-k/n)*rho**k for k in range(1,n))
    se=sqrt(2*(1-r)/8*scale/n)
    threshold=max(.01,normal.inv_cdf(1-alpha)*se)
    return dict(forecast_corr=r,rho=rho,se=se,threshold=threshold,
                probability_at_floor=normal.cdf((.01-threshold)/se),
                shift80=threshold+normal.inv_cdf(.8)*se)

def run():
    verify()
    return dict(conditional=[dict(draws=n,max_hits=cutoff(n),
                probabilities=[pass_probability(n,alpha*k) for k in (.5,1,2)])
                for n in (20000,200000,2000000)],
                scenarios=[sensitivity(r,k) for k in (0,.3) for r in (.9,.95,.99,.999)],
                promotion=False)

if __name__=='__main__':
    out=run()
    path=Path(__file__).with_name('rank_resolution_result.json')
    if path.exists():
        assert json.loads(path.read_text())==out
    else:
        path.write_text(json.dumps(out,indent=2)+'\n')
    print(out['conditional'])
    for v in out['scenarios']:
        print(*(round(i,5) for i in v.values()))
