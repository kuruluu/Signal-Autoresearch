import copy
import sqlite3
import json
import numpy as np
import source_wave as sw
import source_intake as si
import pathway

def run():
    for x,ok in ((99,False),(100,True),(None,False),('100',False)):
        assert si.eligible(dict(stargazers_count=x,archived=False,fork=False))==ok
    assert not si.eligible({})
    w=json.loads((si.HERE/'source_wave01.json').read_text())
    db=sqlite3.connect(':memory:')
    db.executescript("""create table settings(name primary key,value);
    create table tasks(id primary key,priority,packet,status default 'queued',result);
    create table stages(id primary key,parent,stage,added,source);""")
    dup=copy.deepcopy(w)
    dup['cards'].append(dup['cards'][0])
    try:
        sw.admit(db,dup)
        raise AssertionError()
    except sqlite3.IntegrityError:
        pass
    sw.admit(db,w)
    sw.admit(db,w)
    for k in ('rs','har'):
        for _ in range(2):
            sw.refill(db,pathway.add)
        [(key,p)]=db.execute("select id,packet from tasks where status='queued'")
        assert key.endswith(k+'.propose')
        ans=sw.execute(db,key,json.loads(p),lambda *args:dict(direction='insufficient'))
        assert ans['status']=='declined'
        db.execute("update tasks set result=?,status='done' where id=?",(json.dumps(ans),key))
    sw.refill(db,pathway.add)
    assert db.execute('select count(*) from tasks').fetchone()==(2,)
    t=sw.test
    rng=np.random.default_rng(23)
    a=rng.normal(size=(800,6))
    a[:,0]=np.arange(800)*5
    def losses(arr,alt=False):
        return np.array([v for i,v in t.predict(arr,0,alt,lambda:None)])
    def gain(v):
        return 1-v[:,1].sum()/v[:,0].sum()
    assert abs(gain(losses(a)))<.02
    a[:,1]+=a[:,-1]*2
    b=losses(a)
    assert gain(b)>.7
    np.testing.assert_allclose(b,losses(a,True),atol=1e-9)
    a[400:,1:]*=5
    np.testing.assert_array_equal(b[:295],losses(a)[:295])
    a=rng.uniform(1,2,(100,4))
    a[:,1]=3
    a[:,2]=.5
    for k in ('rs','har'):
        r=rng.normal(size=100)
        f=t.feature(k,a,r,47)
        assert f==t.feature(k,a[:48],r[:48],47)
        for delay in (0,1):
            np.testing.assert_allclose(t.inputs(k,delay,False)[1],t.inputs(k,delay,True)[1],atol=1e-8)
    print('PASS',t.controls())

if __name__=='__main__':
    run()
