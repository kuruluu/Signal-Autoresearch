"""Synthetic transfer checks, including independent replay and registration."""
from datetime import date,timedelta
import json
import sqlite3
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest.mock import patch
import numpy as np
import pathway
import stock_quote_transfer as study

db=sqlite3.connect(':memory:')
db.executescript('create table stages(id primary key,parent,stage,added,source);create table tasks(id primary key,priority,packet,status,result);')
study.original.register(db,pathway.add)
db.execute("update tasks set status='done', result=?", (json.dumps(dict(metrics=dict(gain=.01))),))
with TemporaryDirectory() as folder, patch.object(study.src,'ROOT',Path(folder)):
    pin=Path(folder)/'digest.txt'
    pin.write_text(study.VINTAGE)
    for _ in range(2):
        study.register(db,pathway.add)
    tasks=db.execute("select id,packet from tasks where id like 'N.stockquote2.%'").fetchall()
    assert len(tasks)==6
    pin.write_text('b'*64)
    for key,raw in tasks:
        try:
            pathway.run(db,key,json.loads(raw),None)
        except ValueError as exc:
            assert str(exc)=='transfer drift'
        else:
            raise AssertionError('accepted replacement data')
    pin.write_text(study.VINTAGE)
    db.execute("update tasks set result=? where status='done'",(json.dumps(dict(metrics=dict(gain=-.01))),))
    try:
        pathway.run(db,key,json.loads(raw),None)
    except ValueError as exc:
        assert str(exc)=='transfer drift'
    else:
        raise AssertionError('accepted changed comparator')

rng=np.random.default_rng(22)
panel={}
for i in range(365):
    day=str(date(2022,1,1)+timedelta(days=i))
    for s in range(10):
        x=(1.,*rng.normal(size=5))
        panel[day,s]=(None,x,None if x[4]>1 else x[3]+rng.normal()*.3)
for target,rule in zip(study.original.TARGETS,study.original.RULES):
    m,d=study.score(panel,target,rule)
    assert m['passed'] and d['stocks']==10 and min(d['omit_month']+d['omit_stock'])>0
    assert not study.score(panel,target,'imbalance')[0]['passed']
    try:
        study.audit.replay(panel,target,rule,dict(m,passed=False))
    except AssertionError:
        pass
    else:
        raise AssertionError('accepted altered verdict')
try:
    study.score({('2023-01-03','x'):(None,None,None)},'spread','size')
except ValueError as exc:
    assert str(exc)=='transfer date'
else:
    raise AssertionError('invalid year')
print('transfer controls passed')
