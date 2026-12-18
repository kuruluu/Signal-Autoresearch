"""Reviewed cards only. Network is confined to operator admission."""
import json
import re
import sqlite3
import sys
from source_intake import HERE,digest,recheck
import source_test as test

def identity(r):
    if r['kind']=='paper':
        return r['doi'].lower(),re.sub(r'\W','',r['title'].lower())
    a,b=r['before'],r['admission']
    for m in (a,b):
        if type(m.get('stars'))!=int or m['stars']<100 or not all(m.get(k) for k in ('id','url','name','license','utc','branch')):
            raise ValueError('unverified')
    if a['id']!=b['id'] or a['name']!=b['name'] or a['utc']>b['utc'] or r['permalink']!=a['url']+'/blob/'+r['sha']+'/'+r['file']:
        raise ValueError('identity')
    return b['name'],str(b['id'])

def fingerprint():
    return digest({f:digest((HERE/(f+'.py')).read_bytes().replace(b'\r\n',b'\n')) for f in
                   ('source_wave','source_test','spy_vix','spy_range_audit','month_history','spy_range_stability')})

def admit(db,w):
    name=w['wave']
    assert re.fullmatch('w[0-9]+',name)
    with db:
        db.execute('create table if not exists source_waves(name text primary key, body text, hash text, code text)')
        db.execute('create table if not exists source_ids(id text primary key collate nocase, origin text unique, content text unique)')
        db.execute('create table if not exists source_ideas(idea text primary key, wave text, formula text unique)')
        old=db.execute('select hash from source_waves where name=?',(name,)).fetchone()
        if old:
            if old[0]!=digest(w):
                raise ValueError('immutable wave')
            return
        db.execute('insert into source_waves values(?,?,?,?)',(name,json.dumps(w),digest(w),fingerprint()))
        for r in w['cards']:
            db.execute('insert into source_ids values(?,?,?)',(*identity(r),r['source_hash']))
        for k,(doi,repo) in w['ideas'].items():
            paper,code=pair(w,k)
            assert paper['kind']=='paper' and doi in code['related']
            db.execute('insert into source_ideas values(?,?,?)',(k,name,digest(test.RULES[k])))

def pair(w,k):
    cards={identity(r)[0]:r for r in w['cards']}
    return [cards[v] for v in w['ideas'][k]]

def refill(db,add):
    if not db.execute("select 1 from sqlite_master where name='source_waves'").fetchone():
        return
    for name,raw,h,code in db.execute('select * from source_waves order by rowid'):
        w=json.loads(raw)
        for k in w['ideas']:
            root='N.sources1.'+name+'.'+k
            for action in ('propose','score','verify'):
                key=root+'.'+action
                row=db.execute('select status,result from tasks where id=?',(key,)).fetchone()
                if not row:
                    add(db,key,root,'sources1',name,dict(idea=k,action=action,wave_hash=h,code=code))
                    return
                if row[0]=='failed' or (row[0]=='done' and json.loads(row[1])['status']=='declined'):
                    break
                if row[0]!='done':
                    return
        db.execute("insert or ignore into settings values(?,?)",('sources.exhausted.'+name,'No remaining reviewed adapters. Check declines and failures before new wave.'))

def execute(db,key,p,ask):
    raw,h,code=db.execute('select body,hash,code from source_waves where name=?',(p['source'],)).fetchone()
    w=json.loads(raw)
    k=p['idea']
    paper,repo=pair(w,k)
    if not (digest(w)==h==p['wave_hash'] and fingerprint()==code==p['code']):
        raise ValueError('registration drift')
    def check():
        if getattr(ask,'cancelled',lambda:False)():
            raise InterruptedError()
    def previous(action):
        return json.loads(db.execute("select result from tasks where status='done' and id=?",(key.rsplit('.',1)[0]+'.'+action,)).fetchone()[0])
    spec=dict(version=1,code=code,wave=h,idea=k,sources=[paper['source_hash'],repo['source_hash']],formula=test.RULES[k],plan=test.PLAN)
    if p['action']=='propose':
        prompt=('Form one falsifiable SPY risk hypothesis. '+paper['evidence']+' Code analogue: '+repo['role']+'. '+test.RULES[k]+
                ' Does a high value increase or decrease next-week realized variance conditional on past open/close variance, range, momentum and lagged VIX? Give direction, mechanism, confound and measurable out-of-sample falsification. Use insufficient only if no defensible hypothesis and explain why.')
        answer=ask(key,prompt,['direction','mechanism','confound','falsification'],{'direction':['increases','decreases','insufficient']})
        ok=answer['direction']=='increases'
        return dict(status='registered' if ok else 'declined',reason='aligned' if ok else 'unsupported or conflicts with fixed positive direction',proposal=answer,
                    spec=spec,registration=digest([spec,answer]),packet=digest(prompt))
    reg=previous('propose')
    token=digest([spec,reg['proposal']])
    assert reg['status']=='registered' and token==reg['registration']
    verify=p['action']=='verify'
    controls=test.controls()
    scores=test.run(k,verify,check)
    if verify:
        first=previous('score')
        assert first['registration']==token
        for era,s in scores.items():
            for j,v in s.items():
                if isinstance(v,str):
                    assert first['scores'][era][j]==v
                else:
                    test.np.testing.assert_allclose(first['scores'][era][j],v,atol=1e-8,rtol=0)
    status='screen only' if all(s['passed'] for s in scores.values()) else 'failed transfer'
    return dict(status=status if verify else 'awaiting replay',scores=scores,verified=verify,registration=token,controls=controls,promotion=False)

if __name__=='__main__':
    w=json.loads((HERE/sys.argv[1]).read_text())
    db=sqlite3.connect(HERE/'state/lab.db')
    if not (db.execute("select 1 from sqlite_master where name='source_waves'").fetchone() and
            db.execute('select 1 from source_waves where name=?',(w['wave'],)).fetchone()):
        for r in w['cards']:
            if r['kind']=='repo':
                r.update(recheck(r))
        (HERE/sys.argv[1]).write_text(json.dumps(w,indent=2)+'\n')
    admit(db,w)
