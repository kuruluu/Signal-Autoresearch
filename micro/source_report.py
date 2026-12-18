"""Export research evidence without raw prices, model prompts or credentials."""
import json
import sqlite3
import sys
import source_wave as sw

def snapshot(db,name):
    body,h,code=db.execute("select body,hash,code from source_waves where name=?",(name,)).fetchone()
    assert sw.digest(json.loads(body))==h
    prefix='N.sources1.'+name+'.%'
    tasks={}
    for key,status,raw,error in db.execute("select id,status,result,error from tasks where id like ? order by rowid",(prefix,)):
        tasks[key]=dict(state=status,result=json.loads(raw or '{}'),error=error)
    calls=[list(row) for row in db.execute("select task,at,tokens,success from calls where task like ? order by at",(prefix,))]
    reviews=[n for n, in db.execute("select n from reviews where report like ? order by n",('%'+prefix,))]
    return dict(wave=name,hash=h,code=code,tasks=tasks,calls=calls,reviews=reviews)

def replay(w,data):
    # Offline numerical replay from the tracked registration and pinned local inputs.
    assert sw.digest(w)==data['hash']
    if w['wave'] in ('w02','w03','w04','w05','w05b'):
        if w['wave']=='w05b':
            import source_five_b as adapter
        elif w['wave']=='w05':
            import source_five as adapter
        elif w['wave']=='w04':
            import source_four as adapter
        elif w['wave']=='w03':
            import source_papers as adapter
        else:
            import source_next as adapter
        import translation
        assert adapter.code()==data['code']
        tasks=data['tasks']
        prefix='N.sources1.'+w['wave']+'.'+next(iter(w['ideas']))+'.'
        reg=tasks[prefix+'propose']['result']
        if reg['status']=='declined':
            return
        assert reg['spec']['wave']==data['hash'] and reg['spec']['code']==data['code']
        assert reg['registration']==sw.digest([reg['spec'],reg['proposal']])
        scores=(adapter.method if w["wave"] in ("w03","w04","w05","w05b") else adapter.test).run(True,translation.idle_check())
        for action in ('score','verify'):
            r=tasks[prefix+action]['result']
            assert r['registration']==reg['registration']
            adapter.compare(r['scores'],scores)
        print(prefix,'replayed')
        return
    assert sw.fingerprint()==data['code']
    for k in w['ideas']:
        prefix='N.sources1.'+w['wave']+'.'+k+'.'
        tasks=data['tasks']
        r=tasks[prefix+'propose']['result']
        if r['status']=='declined':
            continue
        assert r['spec']['wave']==data['hash'] and r['spec']['code']==data['code']
        assert r['registration']==sw.digest([r['spec'],r['proposal']])
        out=sw.test.run(k,True,lambda:None)
        for step in ('score','verify'):
            v=tasks[prefix+step]['result']
            assert v['registration']==r['registration']
            for era,s in out.items():
                for j,x in s.items():
                    y=v['scores'][era][j]
                    if isinstance(x,str):
                        assert x==y
                    else:
                        sw.test.np.testing.assert_allclose(x,y,rtol=0,atol=1e-8)
        print(k,'replayed')

if __name__=='__main__':
    w=json.loads((sw.HERE/sys.argv[2]).read_text())
    if sys.argv[1]=='snapshot':
        db=sqlite3.connect((sw.HERE/'state/lab.db').as_uri()+'?mode=ro',uri=True)
        print(json.dumps(snapshot(db,w['wave']),indent=2))
    elif sys.argv[1]=='replay':
        replay(w,json.loads((sw.HERE/sys.argv[3]).read_text()))
    else:
        raise SystemExit('snapshot WAVE_FILE | replay WAVE_FILE RESULT_FILE')
