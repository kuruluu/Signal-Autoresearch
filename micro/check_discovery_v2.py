"""Isolated tests. Live verification is a separate bounded worker run."""
import json
from unittest.mock import patch
import check_discovery as old
import discovery_v2 as d
import pathway


def answer(key,prompt,fields,choices):
    if 'choice' in fields:
        return {'choice':'1'}
    return dict(slope='decreases',channel='Overreaction accelerates profit taking by investors',confound='Sector exposure')


def advance(db,ask=answer):
    key=d.refill(db,pathway.add)
    if not key:
        return
    assert not d.refill(db,pathway.add)
    p=json.loads(db.execute('select packet from tasks where id=?',(key,)).fetchone()[0])
    result=pathway.run(db,key,p,ask)
    assert result['promotion'] is False
    db.execute("update tasks set status='done',result=? where id=?",(json.dumps(result),key))
    return result


def fixture():
    db=old.fixture()
    db.executescript("create table settings(name primary key,value);insert into settings values('mode','run');")
    return db


def test():
    db=fixture()
    db.execute("insert into tasks(id,status,result) values('N.discovery1.001.propose','done',?)",
               (json.dumps(dict(status='declined')),))
    def decline(*a):
        r=answer(*a)
        if 'slope' in r:
            r['slope']='no_link'
        return r
    first=advance(db,decline)
    assert first['status']=='declined'
    used={frozenset([first['anchor'],first['partner']])}
    with patch.object(d.v1,'evaluate',return_value=dict(gain=-.01,passed=False)):
        while True:
            r=advance(db)
            if not r:
                break
            pair=frozenset([r['anchor'],r['partner']])
            assert pair not in used and r['sign']==-1
            used.add(pair)
            assert advance(db)['status']=='tested'
            assert advance(db)['verified']
    assert len(used)==33
    assert {frozenset(('high',b)) for b in d.CONTEXT}<=used
    db=fixture()
    db.execute("insert into settings values(?,?)",(d.BUDGET,json.dumps(dict(attempts=3,verified=1))))
    with patch.object(d.v1,'evaluate',return_value=dict(gain=-.01,passed=False)):
        for _ in range(3):
            assert advance(db)
    assert not advance(db)
    assert db.execute("select value from settings where name='mode'").fetchone()[0]=='pause'
    assert not db.execute('select 1 from settings where name=?',(d.BUDGET,)).fetchone()
    print('33 unique pairs including one decline, alternative preservation, verification, pause and exhaustion passed')


if __name__=='__main__':
    test()
