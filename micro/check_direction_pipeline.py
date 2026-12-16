"""Isolated queue and numerical controls. No historical outcomes."""
import json
import sqlite3
from unittest.mock import patch
import numpy as np
import pathway
import direction_pipeline as dp

db=sqlite3.connect(':memory:')
db.executescript("""create table stages(id primary key,parent,stage,added,source);
create table tasks(id primary key,priority,packet,status default 'queued',result);""")
def ask(key,prompt,fields,*args):
    return {field:'no' for field in fields}

with patch.object(dp,'evaluate',return_value=dict(gain=-.01,passed=False)):
    for key,p in dp.manifest():
        assert dp.refill(db,pathway.add)==key
        assert dp.refill(db,pathway.add) is None
        assert db.execute("select count(*) from tasks where status='queued'").fetchone()[0]==1
        packet=json.loads(db.execute('select packet from tasks where id=?',(key,)).fetchone()[0])
        assert packet==p
        try:
            pathway.run(db,key,dict(p,digest='changed'),ask)
        except ValueError as exc:
            assert str(exc)=='manifest drift'
        else:
            raise AssertionError('changed packet')
        result=pathway.run(db,key,p,ask)
        if p['step']=='verify':
            assert result['reproduced'] and not result['followup']
        assert not result['promotion']
        db.execute("update tasks set status='done',result=? where id=?",(json.dumps(result),key))
    assert dp.refill(db,pathway.add) is None
    assert db.execute('select count(*) from tasks').fetchone()[0]==12

rng=np.random.default_rng(817)
c=100*np.exp(rng.normal(0,.01,(200,9)).cumsum(0))
o=c*np.exp(rng.normal(0,.01,c.shape))
v=np.exp(rng.normal(15,.3,c.shape))
f=dp.features(o,c,v,150)
np.testing.assert_array_equal(f,dp.features(o[:151],c[:151],v[:151],150))
np.testing.assert_allclose(f[7,0],np.corrcoef(c[130:151,0]/c[129:150,0]-1,np.diff(np.log(v[129:151,0])))[0,1])
np.testing.assert_allclose(f[9,0],-sum(abs(c[i,0]/o[i,0]-1)/(v[i,0]*c[i,0]) for i in range(130,151))/21)
raw=rng.normal(size=(248,10,9))
z=dp.design(raw,'demand',False)
t=np.arange(248)*5
y=z[:,:,-1]+rng.normal(0,.05,(248,9))
pred,slope=dp.fit(z,y,t)
assert slope>0 and dp.panel.corr(pred[1],y[78:]).mean()>.95
np.testing.assert_allclose(pred,dp.fit(z,y,t,True)[0],atol=1e-10)
y[77:]+=rng.normal(size=y[77:].shape)
np.testing.assert_array_equal(dp.fit(z,y,t)[0][:,:26],pred[:,:26])
raw[:,7]=-raw[:,0]
try:
    dp.design(raw,'demand',False)
except ValueError as exc:
    assert str(exc)=='rank alias'
else:
    raise AssertionError('duplicate')
print('all 12 transitions, alias, maturity and fit controls passed')
