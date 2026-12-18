"""Private PDF inbox. No web, credentials, order or executable adapters."""
import html, hashlib, json, logging, re, sqlite3, sys, time, unicodedata
from pathlib import Path
ROOT=Path(__file__).resolve().parent/'state'/'papers'
BOX=ROOT/'inbox'

def connect(root=ROOT):
    root.mkdir(exist_ok=True,parents=True)
    db=sqlite3.connect(root/'reading.db',timeout=10)
    db.row_factory=sqlite3.Row
    db.executescript("""
    PRAGMA journal_mode=WAL;
    CREATE TABLE IF NOT EXISTS papers(id TEXT PRIMARY KEY,doi TEXT UNIQUE,title_key TEXT UNIQUE,meta TEXT,pages INTEGER,weak TEXT);
    CREATE TABLE IF NOT EXISTS work(id INTEGER PRIMARY KEY,paper TEXT,kind TEXT,level INTEGER,body TEXT,priority INTEGER,result TEXT,tries INTEGER DEFAULT 0,error TEXT,finished REAL);
    CREATE TABLE IF NOT EXISTS audit(n INTEGER PRIMARY KEY,report TEXT);
    CREATE TABLE IF NOT EXISTS rejected(file TEXT PRIMARY KEY,reason TEXT);
    CREATE INDEX IF NOT EXISTS waiting ON work(priority,id) WHERE finished IS NULL;
    """)
    return db

def norm(t):
    return ' '.join(unicodedata.normalize('NFKC',t).split())

def canonical(t):
    return re.sub('[^a-z0-9]','',norm(t).lower())

def segments(pages):
    chunk=[]
    size=0
    for page,text in enumerate(pages,1):
        for sentence in re.split(r'(?<=[.!?])\s+',text):
            while sentence:
                end=len(sentence.encode()[:430].decode(errors='ignore'))
                if end<len(sentence):
                    end=max(sentence.rfind(' ',0,end),end if ' ' not in sentence[:end] else 1)
                part=sentence[:end].strip()
                sentence=sentence[end:].strip()
                if not part:
                    continue
                n=len(part.encode())+16
                if size+n>1810 or len(chunk)>=18:
                    yield chunk
                    chunk=[]
                    size=0
                chunk.append([page,part])
                size+=n
    if chunk:
        yield chunk

def add(db,f,check=lambda:None):
    import pypdf
    if f.is_symlink() or f.with_suffix('.json').is_symlink() or not 2000<f.stat().st_size<20000000:
        raise ValueError('unsafe file')
    m=json.loads(f.with_suffix('.json').read_text(encoding='utf-8-sig'))
    sha=hashlib.sha256(f.read_bytes()).hexdigest()
    if m['sha256']!=sha or not m['license'] or not m['url'].startswith('https://') or 'token=' in m['url'].lower():
        raise ValueError('metadata')
    doi=m['doi'].lower()
    if not re.fullmatch(r'10\.\d{4,9}/[a-z0-9./_()-]+',doi):
        raise ValueError('doi')
    title=canonical(html.unescape(m['title']))
    if db.execute('select 1 from papers where id=? or doi=? or title_key=?',(sha,doi,title)).fetchone():
        return
    pdf=pypdf.PdfReader(f)
    if pdf.is_encrypted or not 2<=len(pdf.pages)<=180:
        raise ValueError('page limits')
    pages=[]
    for page in pdf.pages:
        check()
        pages.append(norm(page.extract_text()))
    if len(title)<12 or title not in canonical(' '.join(pages[:3])):
        raise ValueError('title mismatch')
    if re.search(r'\b202[45]\b',' '.join(pages)):
        raise ValueError('year review')
    weak=[i for i,v in enumerate(pages,1) if len(v)<80]
    if len(weak)>len(pages)*.25:
        raise ValueError('OCR required')
    blocks=list(segments(pages))
    if not blocks or len(blocks)>600:
        raise ValueError('packet limits')
    assert ''.join(''.join(t.split()) for b in blocks for _,t in b)==''.join(''.join(t.split()) for t in pages)
    m['file']=f.name
    priority=2 if m.get('prior') else 1 if f.name=='p117.pdf' else 5
    with db:
        db.execute('insert into papers values(?,?,?,?,?,?)',(sha,doi,title,json.dumps(m),len(pages),json.dumps(weak)))
        for b in blocks:
            db.execute("insert into work(paper,kind,level,body,priority) values(?,'read',0,?,?)",(sha,json.dumps(b),priority))
        db.execute('delete from rejected where file=?',(f.name,))

def scan(db,check=lambda:None):
    logging.getLogger('pypdf').setLevel(logging.ERROR)
    for f in sorted(BOX.glob('*.pdf')):
        if not f.with_suffix('.json').exists():
            continue
        check()
        try:
            add(db,f,check)
        except InterruptedError:
            raise
        except Exception as e:
            with db:
                db.execute('insert or replace into rejected values(?,?)',(f.name,type(e).__name__+': '+str(e)[:70]))

def status(db):
    return dict(papers=db.execute('select count(*) from papers').fetchone()[0],
        pages=db.execute('select sum(pages) from papers').fetchone()[0],
        jobs=[tuple(r) for r in db.execute('select kind,count(*),count(result),sum(tries>=3 and result is null) from work group by kind')],
        rejected=[tuple(r) for r in db.execute('select * from rejected')],
        checkpoints=db.execute('select count(*) from audit').fetchone()[0])

if __name__=='__main__':
    db=connect()
    if '--scan' in sys.argv:
        import thermal
        guard=thermal.Guard(ROOT.parent)
        def check():
            if guard.marker.exists() or guard.sample()[0] not in ('cool','warm'):
                raise InterruptedError('thermal')
        scan(db,check)
    print(status(db))
