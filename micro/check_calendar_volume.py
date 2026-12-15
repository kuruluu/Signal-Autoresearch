"""Offline queue, numerical and calendar controls."""
import json
import sqlite3
from datetime import date
import numpy as np
import calendar_volume as cv
import pathway

db=sqlite3.connect(':memory:')
db.executescript('create table stages(id primary key,parent,stage,added,source);create table tasks(id primary key,priority,packet);')
for _ in range(2):
    cv.register(db,pathway.add)
rows=db.execute('select id,packet from tasks').fetchall()
assert len(rows)==6
for key,raw in rows:
    p=json.loads(raw)
    try:
        pathway.run(db,key,dict(p,digest='changed'),None)
    except ValueError as e:
        assert str(e)=='calendar volume drift'
    else:
        raise AssertionError('accepted substitution')
assert cv.shift(date(2023,6,30),1)==date(2023,7,3)
assert cv.indicator(date(2023,7,3),'first') and cv.indicator(date(2023,9,29),'last')
assert cv.indicator(date(2023,9,15),'third') and not cv.indicator(date(2023,9,22),'third')
rng=np.random.default_rng(932)
x=np.column_stack([np.ones(240),rng.normal(size=(240,3)),rng.integers(2,size=240)])
for b in (0.,.15):
    assert abs(cv.solve(x,x[:,1]+b*x[:,-1])[-1]-b)<1e-10
print('Six immutable tasks, calendar, null and planted checks passed.')
