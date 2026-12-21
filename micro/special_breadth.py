"""Read published aggregates only. Never change the paper work queue."""
from datetime import datetime
from fractions import Fraction
from statistics import correlation
import hashlib,json,re,sqlite3
from pathlib import Path
from publish_result import publish

ROOT=Path(__file__).resolve().parent/'state/papers'

def ranks(x):
    return [sum((v>u)-(v<u) for u in x) for v in x]

def measure(rows):
    if len(rows)<5:
        return None
    return correlation(ranks([abs(v) for _,v,_,_ in rows]),
                       ranks([Fraction(a,b) for _,_,a,b in rows]))

def group(rows,total):
    assert sum(a for _,_,a,_ in rows)==total
    loo=[measure(rows[:i]+rows[i+1:]) for i in range(len(rows))]
    other=[v for v in rows if v[0].year!=2008]
    return dict(n=len(rows),events=total,issues=sum(b for _,_,_,b in rows),
                rho=measure(rows),leave_one=[min(loo),max(loo)],
                outside_2008=len(other),outside_rho=measure(other))

def run():
    db=sqlite3.connect((ROOT/'reading.db').as_uri()+'?mode=ro',uri=True)
    key,meta=db.execute('select id,meta from papers where id=(select paper from work where id=591)').fetchone()
    info=json.loads(meta)
    assert '10.1371/journal.pone.0160152' in info['url']
    assert hashlib.sha256((ROOT/'inbox'/info['file']).read_bytes()).hexdigest()==key
    pages=[(n,t) for b, in db.execute("select body from work where paper=? and kind='read' order by id",(key,)) for n,t in json.loads(b)]
    db.close()
    table=' '.join(t for n,t in pages if n==5)
    assert any(n==6 and '3126' in t and '1600' in t for n,t in pages)
    rows=[(datetime.strptime(d,'%m/%d/%Y'),float(r),int(a),int(b)) for d,r,a,b in
          re.findall(r'(\d+/\d+/\d{4}) (-?[\d.]+)% (\d+) / (\d+)',table)]
    assert len(rows)==len(set(d for d,_,_,_ in rows))==32
    assert all(0<a<=b and abs(v)>=5 and d.year<2017 for d,v,a,b in rows)
    assert sum(v<0 for _,v,_,_ in rows)==21
    return dict(source=key,crash=group([r for r in rows if r[1]<0],3126),
                rebound=group([r for r in rows if r[1]>0],1600),promotion=False)

if __name__=='__main__':
    out=run()
    publish(Path(__file__).with_name('special_breadth_result.json'),out)
    print(out)
