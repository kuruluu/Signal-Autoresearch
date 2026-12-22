"""Offline synthetic and queue controls for ETF combinations."""
import json
import sqlite3
import pair_translation as pt
import pathway
from pair_translation import np

x = np.array([[1.,0.,-1.],[0.,1.,-1.]])
y = np.array([[1.,-2.,1.],[-2.,1.,1.]])
np.testing.assert_allclose([pt.overlap(x,x+42),pt.overlap(x,-x),pt.overlap(x,y)],
                           [1,-1,0],atol=1e-12)
try:
    pt.overlap(x,x*0)
except ValueError:
    pass
else:
    raise AssertionError('constant score accepted')
db = sqlite3.connect(':memory:')
db.executescript("""
create table stages(id primary key,parent,stage,added,source);
create table tasks(id primary key,priority,packet,status default 'queued');
""")
for key,p in pt.manifest():
    assert 'day_reversal' not in p['pair']
    assert pt.refill(db,pathway.add)==key
    assert pt.refill(db,pathway.add) is None
    assert json.loads(db.execute('select packet from tasks where id=?',(key,)).fetchone()[0])==p
    db.execute("update tasks set status='done' where id=?",(key,))
assert pt.refill(db,pathway.add) is None
print('Synthetic overlap and queue checks passed')
