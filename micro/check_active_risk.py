"""Synthetic forecasts and chronology controls."""
import sqlite3
from datetime import date,timedelta
import numpy as np
import pathway
import active_risk as ar

db=sqlite3.connect(':memory:')
db.executescript('create table stages(id primary key,parent,stage,added,source);create table tasks(id primary key,priority,packet);')
for _ in range(2):
    ar.register(db,pathway.add)
assert db.execute('select count(*) from tasks').fetchone()[0]==4
rng=np.random.default_rng(818)
days=[str(date(2018,1,1)+timedelta(days=i)) for i in range(2000)]
o=np.exp(rng.normal(0,.01,(len(days),9)).cumsum(0))
v=np.exp(rng.normal(size=o.shape))
spy=dict(opens=dict(zip(days,np.exp(rng.normal(0,.01,len(days)).cumsum()))),dividends={})
def sample(prices,volume,rule):
    return ar.sample((None,days,prices,None,None,dict(volume=volume),np.zeros_like(prices),spy),rule)
for rule,sign in zip(ar.RULES,(1,-1)):
    t,x,y,start,_=sample(o,v,rule)
    cut=t[start]
    a,b=o.copy(),v.copy()
    a[cut+1:]*=rng.uniform(.9,1.1,a[cut+1:].shape)
    b[cut+1:]*=2
    _,z,w,_,_=sample(a,b,rule)
    np.testing.assert_array_equal(z[:start+1],x[:start+1])
    np.testing.assert_array_equal(ar.predict(t,x,y,start)[0][0],ar.predict(t,z,w,start)[0][0])
    noise=rng.normal(size=y.shape)
    assert not ar.evaluate(t,x,noise,start,rule)['passed']
    assert ar.evaluate(t,x,noise+sign*20*x[:,:,-1],start,rule)['passed']
    i=t[start]
    market=np.array([spy['opens'][days[j+1]]/spy['opens'][days[j]]-1 for j in range(i+1,i+6)])
    np.testing.assert_allclose(y[start],ar.logms(o[i+2:i+7]/o[i+1:i+6]-1-market[:,None]))
print('active risk controls passed')
