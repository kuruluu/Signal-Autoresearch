"""Index completed standalone research without submitting it for a second score."""
import json
import sqlite3
from source_intake import HERE,digest,recheck
from source_wave import identity

SOURCE='1b80d2e90428a54ccd0be0c9ab71c72fa736ec06d8a538899a3b1e9b00a92098'
RESULT='b8cf053603114b1785f705343a17c8405d727ff2bfd1f8dbfbad42f3983f1b43'

def packet():
    w=json.loads((HERE/'source_wave06.json').read_text())
    result=json.loads((HERE/'variance_break_result.json').read_text())
    if digest(w)!=SOURCE or digest(result)!=RESULT or any(s['passed'] for s in result.values()):
        raise ValueError('incorrect frozen input')
    files=['VARIANCE_BREAK.md','variance_break.py','source_test.py','spy_vix.py']
    pins={f:digest((HERE/f).read_bytes().replace(b'\r\n',b'\n')) for f in files}
    return dict(wave='w06',idea='variance_break',source=SOURCE,result=RESULT,
                pins=pins,status='completed unsupported',cards=w['cards'])

def index(db,p):
    name=p['wave']
    with db:
        db.execute('BEGIN IMMEDIATE')
        db.execute('CREATE TABLE IF NOT EXISTS standalone_reviews(wave TEXT PRIMARY KEY, body TEXT, hash TEXT)')
        old=db.execute('SELECT body,hash FROM standalone_reviews WHERE wave=?',(name,)).fetchone()
        if old:
            body=json.loads(old[0])
            if digest(body)!=old[1] or body!=p:
                raise ValueError('immutable review')
        else:
            if db.execute('SELECT 1 FROM source_waves WHERE name=?',(name,)).fetchone():
                raise ValueError('worker wave collision')
            db.execute('INSERT INTO standalone_reviews VALUES(?,?,?)',(name,json.dumps(p),digest(p)))
            for r in p['cards']:
                db.execute('INSERT INTO source_ids VALUES(?,?,?)',(*identity(r),r['source_hash']))
            db.execute('INSERT INTO source_ideas VALUES(?,?,?)',(p['idea'],name,p['pins']['VARIANCE_BREAK.md']))
        for r in p['cards']:
            key,origin=identity(r)
            row=db.execute('SELECT origin,content FROM source_ids WHERE id=?',(key,)).fetchone()
            if row!=(origin,r['source_hash']):
                raise ValueError('source index drift')
        if db.execute('SELECT wave,formula FROM source_ideas WHERE idea=?',(p['idea'],)).fetchone()!=(name,p['pins']['VARIANCE_BREAK.md']):
            raise ValueError('idea index drift')

def test(p):
    db=sqlite3.connect(':memory:')
    db.executescript('CREATE TABLE source_waves(name TEXT); CREATE TABLE source_ids(id TEXT PRIMARY KEY COLLATE NOCASE,origin TEXT UNIQUE,content TEXT UNIQUE); CREATE TABLE source_ideas(idea TEXT PRIMARY KEY,wave TEXT,formula TEXT UNIQUE);')
    index(db,p)
    index(db,p)
    for other in (dict(p,status='altered'),dict(p,wave='w07')):
        try:
            index(db,other)
        except (ValueError,sqlite3.IntegrityError):
            pass
        else:
            raise AssertionError('collision accepted')
    assert db.execute('SELECT count(*) FROM standalone_reviews').fetchone()[0]==1
    assert db.execute('SELECT count(*) FROM source_ids').fetchone()[0]==12

def run():
    p=packet()
    test(p)
    db=sqlite3.connect((HERE/'state/lab.db').as_uri()+'?mode=rw',uri=True,timeout=5)
    found=db.execute("SELECT 1 FROM sqlite_master WHERE name='standalone_reviews'").fetchone()
    old=found and db.execute("SELECT body FROM standalone_reviews WHERE wave='w06'").fetchone()
    if old:
        saved=json.loads(old[0])
        for r,s in zip(p['cards'],saved['cards'],strict=True):
            if r['kind']=='repo':
                r['registry_check']=s['registry_check']
    else:
        for r in p['cards']:
            if r['kind']=='repo':
                r['registry_check']=recheck(r)['admission']
    index(db,p)
    index(db,p)
    print(digest(p),[r['registry_check']['stars'] for r in p['cards'] if r['kind']=='repo'])
    path=HERE/'wave06_registry.json'
    summary=dict(hash=digest(p),checks=[r['registry_check'] for r in p['cards'] if r['kind']=='repo'])
    if path.exists():
        original=json.loads(path.read_text())
        archived=packet()
        repos=[r for r in archived['cards'] if r['kind']=='repo']
        for r,verification in zip(repos,original['checks'],strict=True):
            assert verification['id']==r['before']['id'] and verification['stars']>=100
            r['registry_check']=verification
        assert digest(archived)==original['hash']
    else:
        with path.open('x') as f:
            json.dump(summary,f,indent=2)
            f.write('\n')

if __name__=='__main__':
    run()
