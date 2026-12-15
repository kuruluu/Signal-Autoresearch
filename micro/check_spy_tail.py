"""Queue, strict maturity, calibration, and signal controls."""
import sqlite3
import numpy as np
import spy_tail as study
import pathway

db=sqlite3.connect(':memory:')
db.executescript('create table stages(id primary key,parent,stage,added,source);create table tasks(id primary key,priority,packet);')
for _ in range(2):
    study.register(db,pathway.add)
assert db.execute('select count(*) from tasks').fetchone()[0]==3
rng=np.random.default_rng(816)
t=np.arange(3000)*5
scale=np.ones((len(t),5))
scale[:,3]=rng.choice([.2,3.],size=len(t))
r=rng.normal(size=len(t))*scale[:,3]
idx,q=study.quantiles(t,scale,r)
assert idx[0]==105
n=300
changed=r.copy()
changed[n-1:]=-1000
_,altered=study.quantiles(t,scale,changed)
np.testing.assert_array_equal(q[idx<=n],altered[idx<=n])
for j in (0,77,1111):
    i=idx[j]
    eligible=t+6<t[i]
    ref=np.quantile(r[eligible,None]/scale[eligible],.1,axis=0,method='inverted_cdf')*scale[i]
    np.testing.assert_allclose(q[j],ref)
for k in range(3):
    assert study.score(q,r[idx],k)['passed']
null=q.copy()
null[:,3]=null[:,0]
assert not study.score(null,r[idx],0)['passed']
print('tail controls passed')
