"""Distinguish stable stock identity from changing quote activity."""
from datetime import date,timedelta
import numpy as np
from quote_activity_mechanism import diagnostic


def fixture(effect):
    rng=np.random.default_rng(911)
    panel={}
    for i in range(365):
        d=str(date(2022,1,1)+timedelta(days=i))
        for s in range(10):
            a,b,v,noise=rng.normal(size=4)
            x=(1,a,b,0,s+.3*v,0)
            panel[d,s]=(None,x,-s+effect*v+.1*noise)
    return panel


stable=diagnostic(fixture(0))
assert stable['pooled']['gain']>.9 and not stable['passed']
data=fixture(-1)
moving=diagnostic(data)
assert moving['passed'] and moving['within']['gain']>.9
for (d,s),(_,x,y) in list(data.items()):
    if d>='2022-07-01':
        data[d,s]=(None,x,-y)
        data[d,s+20]=(None,x,y)
changed=diagnostic(data)
assert changed['coverage']==.5 and not changed['passed']
for mode in ('pooled','within'):
    assert changed[mode]['slopes']==moving[mode]['slopes']
    assert changed[mode]['baseline_slopes']==moving[mode]['baseline_slopes']

# Explicit stock intercepts on an unbalanced panel independently check
# centering, training-only intercepts and equal day weighting.
from collections import defaultdict
from statistics import fmean
unbalanced={key:row for i,(key,row) in enumerate(fixture(-.5).items())
            if i%7 and i%13}
estimate=diagnostic(unbalanced)['within']
losses=[]
for width in (2,3):
    train=[]
    later=[]
    for (day,s),(_,x,y) in unbalanced.items():
        features=[*np.eye(10)[s],*[x[1],x[2],x[4]][:width]]
        (train if day<'2022-07-01' else later).append((day,features,y))
    _,X,Y=zip(*train)
    beta=np.linalg.lstsq(X,Y,rcond=None)[0]
    np.testing.assert_allclose(beta[10:],estimate['slopes' if width==3 else 'baseline_slopes'])
    errors=defaultdict(list)
    for day,x,y in later:
        errors[day].append((y-np.dot(x,beta))**2)
    losses.append(fmean(fmean(v) for v in errors.values()))
np.testing.assert_allclose(1-losses[1]/losses[0],estimate['gain'],atol=1e-12)
assert not diagnostic({('2022-01-01',1):(None,None,None)})['passed']
print('mechanism controls passed')
