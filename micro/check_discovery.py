"""Isolated workflow tests and synthetic panel execution with a mock generator."""
import json
import sqlite3
from unittest.mock import patch
import numpy as np
import auto_discovery as d
import pathway
import translation


def fixture():
    db=sqlite3.connect(':memory:')
    db.executescript("""create table stages(id primary key,parent,stage,added,source);
    create table tasks(id primary key,priority,packet,status default 'queued',result);
    create table experiments(fingerprint primary key);""")
    assert not d.refill(db,pathway.add)
    for parent in d.PARENTS:
        db.execute("insert into tasks(id,status,result) values(?,'done',?)",
                   (parent,json.dumps(dict(reproduced=True,followup=False))))
    return db


def ask(key,prompt,fields,choices):
    return {k:choices[k][0] if k in choices else 'synthetic' for k in fields}


def run(db,fn=ask):
    key=d.refill(db,pathway.add)
    if not key:
        return
    assert d.refill(db,pathway.add) is None
    p=json.loads(db.execute("select packet from tasks where id=?",(key,)).fetchone()[0])
    result=pathway.run(db,key,p,fn)
    assert result['promotion'] is False
    db.execute("update tasks set status='done', result=? where id=?",(json.dumps(result),key))
    return result


def controls(check):
    db=fixture()
    db.execute("insert into tasks(id) values('other')")
    assert not d.refill(db,pathway.add)
    db.execute("delete from tasks where id='other'")
    key=d.refill(db,pathway.add)
    p=json.loads(db.execute('select packet from tasks where id=?',(key,)).fetchone()[0])
    try:
        d.propose(key,p,lambda *a:dict(ask(*a),partner='unknown'))
    except ValueError:
        pass
    else:
        raise AssertionError('accepted arbitrary token')
    db.execute("update tasks set status='failed' where id=?",(key,))
    decline=lambda *a:dict(ask(*a),partner='decline')
    assert run(db,decline)['status']=='declined'
    assert run(db)['status']=='registered'
    with patch.object(d,'version',return_value='drift'):
        assert not d.refill(db,pathway.add)
    db=fixture()
    fingerprints=set()
    with patch.object(d,'evaluate',return_value=dict(gain=-.01,passed=False)):
        while True:
            check()
            result=run(db)
            if not result:
                break
            assert result['formula_hash'] not in fingerprints
            fingerprints.add(result['formula_hash'])
            assert run(db)['status']=='tested'
            assert run(db)['status']=='unsupported'
    assert len(fingerprints)==len(d.PAIRS)-3
    assert d.refill(db,pathway.add) is None
    print(len(fingerprints),'unique hypotheses through exhaustion')
    rng=np.random.default_rng(819)
    z=rng.normal(size=(248,9,10))
    t=np.arange(248)*5
    y=z[:,:,-1]+rng.normal(0,.1,(248,9))
    pred,b=d.forecast(z,y,t,False)
    assert b>.7
    np.testing.assert_allclose(pred,d.forecast(z,y,t,True)[0],atol=1e-10)
    y[77:]*=-1
    np.testing.assert_array_equal(pred[:,:26],d.forecast(z,y,t,False)[0][:,:26])
    check()


if __name__=='__main__':
    check=translation.idle_check()
    check()
    controls(check)
    db=fixture()
    with patch.object(d.dp,'inputs') as inputs:
        rng=np.random.default_rng(11)
        c=100*np.exp(rng.normal(0,.01,(1510,9)).cumsum(0))
        o=c*np.exp(rng.normal(0,.002,c.shape))
        v=rng.uniform(1e5,1e7,c.shape)
        data=(None,['2023-01-01']*len(c),o,c,None,dict(close=c,volume=v,dollar=c*v),np.zeros_like(c),{})
        inputs.return_value=data,252+5*np.arange(248),rng.normal(size=(248,9))
        assert run(db)['status']=='registered'
        assert run(db)['status']=='tested'
        check()
        assert run(db)['verified']
    print('controls passed')
