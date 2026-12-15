"""Planted exposure, null, strict maturation and direct fit checks."""
import sqlite3
import numpy as np
import down_beta as study
import pathway

db=sqlite3.connect(':memory:')
db.executescript('create table stages(id primary key,parent,stage,added,source);create table tasks(id primary key,priority,packet);')
for _ in range(2):
    study.register(db,pathway.add)
assert db.execute('select count(*) from tasks').fetchone()[0]==4
rng=np.random.default_rng(763)
t=np.arange(250)*5
m=np.minimum(0,rng.normal(size=(250,5)))
noise=rng.normal(size=(250,5,9))
noise-=noise.mean(2,keepdims=True)
for rule in study.RULES:
    x=np.array([study.features(rng.normal(size=(126,9)),rng.normal(size=126),rule) for _ in t])
    assert not study.evaluate(t,x,m,noise,100)['passed']
    y=noise+8*m[:,:,None]*x[:,None,:,-1]
    assert study.evaluate(t,x,m,y,100)['passed']
    pred,_=study.predict(t,x,m,y,100)
    changed=y.copy()
    changed[99:]+=100
    np.testing.assert_array_equal(pred[0],study.predict(t,x,m,changed,100)[0][0])
    for i in (100,175,249):
        mask=(t[:,None]+6<t[i])&(m<0)
        A=(x[:,None,:,:]*m[:,:,None,None])[mask].reshape(-1,x.shape[-1])
        b=y[mask].ravel()
        for j,k in enumerate((-1,None)):
            beta=np.linalg.lstsq(A[:,:k],b,rcond=None)[0]
            np.testing.assert_allclose(x[i,:,:k]@beta,pred[i-100,j],atol=1e-10)
print('downside controls passed')
