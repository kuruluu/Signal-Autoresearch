"""No historical quote observations used in the controls."""
from datetime import date,timedelta
import sqlite3
import numpy as np
import pathway
import quote_choice as qc

db=sqlite3.connect(':memory:')
db.executescript('create table stages(id primary key,parent,stage,added,source);create table tasks(id primary key,priority,packet);')
for _ in range(2):
    qc.register(db,pathway.add)
assert db.execute('select count(*) from tasks').fetchone()[0]==4
rng=np.random.default_rng(32)
panel={}
pairs=[]
for i in range(364):
    day=str(date(2022,1,1)+timedelta(days=i))
    for s in ('B','A'):
        x=(1,*rng.normal(size=4))
        panel[day,s]=(None,x,.1*x[1]+.1*x[2]-x[4])
    if i>182:
        pairs.append((str(date.fromisoformat(day)-timedelta(days=1)),'2022-01-01',day,'B','A'))
for rule in qc.RULES:
    choices=qc.decide('2022',rule,pairs,panel)
    masked={k:(d,x,None if k[0]>='2022-07-01' else y) for k,(d,x,y) in panel.items()}
    assert qc.decide('2022',rule,pairs,masked)==choices
    assert qc.evaluate(choices,panel)['passed']
    assert not qc.evaluate(choices,masked)['passed']
    tied=dict(panel)
    for d,a,b,l,r in pairs:
        tied[b,l]=panel[b,r]
    assert all(c[-2:]==('A','A') for c in qc.decide('2022',rule,pairs,tied))
sample=[('2022-07-01','x','A','B','A','B'),('2022-07-01','x','A','C','A','A'),
        ('2022-10-01','y','C','D','C','D'),('2022-10-02','z','A','B','A','B')]
quotes={k:(None,None,np.log(v) if v else None) for k,v in
        [(('x','A'),3),(('x','B'),1),(('y','C'),5),(('y','D'),2),(('z','A'),0),(('z','B'),1)]}
m=qc.evaluate(sample,quotes)
assert m['usable']==[.75,1.] and m['coverage']==2/3
np.testing.assert_allclose([m['gain'],m['stress'],*m['halves']],[2,-2,1,3])
print('choice controls passed')
