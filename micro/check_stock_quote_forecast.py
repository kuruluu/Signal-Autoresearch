"""Offline registration, leakage and sensitivity controls."""
import json
import sqlite3
from datetime import date,timedelta
import numpy as np
import stock_quote_forecast as sq
import pathway

db=sqlite3.connect(':memory:')
db.executescript('create table stages(id primary key,parent,stage,added,source);create table tasks(id primary key,priority,packet);')
for _ in range(2):
    sq.register(db,pathway.add)
tasks=db.execute('select id,packet from tasks').fetchall()
assert len(tasks)==6
for key,raw in tasks:
    try:
        pathway.run(db,key,dict(json.loads(raw),digest='changed'),None)
    except ValueError as e:
        assert str(e)=='stock quote drift'
    else:
        raise AssertionError('accepted substitution')
rng=np.random.default_rng(99)
data=[]
for i in range(365):
    day=str(date(2023,1,1)+timedelta(days=i))
    for j in range(8):
        x=[1.,*rng.normal(size=5)]
        data.append((day,x,None if x[4]>1 else x[3]+rng.normal()*.2))
for target,rule in zip(sq.TARGETS,sq.RULES):
    assert sq.evaluate(data,target,rule)['passed']
    assert not sq.evaluate(data,target,'imbalance')['passed']
    changed=[(d,x,None if y is not None else 2.) if d>='2023-07-01' else (d,x,y) for d,x,y in data]
    assert sq.evaluate(data,target,rule)['slope']==sq.evaluate(changed,target,rule)['slope']
print('controls passed')
