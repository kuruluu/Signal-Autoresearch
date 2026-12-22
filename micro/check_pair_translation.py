"""Check paired books from local ledgers without opening market data."""
import json
import math
import sqlite3
from pathlib import Path
from publish_result import publish

root = Path(__file__).resolve().parent
state = root/'state'
db = sqlite3.connect((state/'lab.db').as_uri()+'?mode=ro',uri=True)
prefix = 'N.pair1.high_intermediate12.'
def load(step):
    row = db.execute("select result from tasks where id=? and status='done'",(prefix+step,)).fetchone()
    assert row, step
    return json.loads(row[0])

result = load('test')
assert load('replay')['reproduced'] and not result['promotion']
def histories(step):
    folder, = (state/'ledgers').glob(prefix+step+'-*')
    return {path.name:path.read_bytes() for path in folder.iterdir()}
a,b = histories('test'),histories('replay')
assert a.keys()==b.keys()
assert all(a[k]==b[k] for k in a if k!='index.json')
books = json.loads(a['index.json'])['books']
assert len(books)==36 and books==json.loads(b['index.json'])['books']
seen = set()
for book in books:
    name,policy,bps = book['id'].split('-',1)[1].split('-')
    cost = bps[:-2]
    seen.add((name,policy,cost))
    r = result['books'][name][policy][cost]
    for k in ('fees','ending','turnover'):
        assert math.isclose(book[k],r[k],abs_tol=1e-7)
    assert math.isclose(book['fees'],book['turnover']*int(cost)/10000,abs_tol=1e-7)
    assert math.isclose((book['ending']/10000)**(252/850)-1,r['cagr'],abs_tol=1e-10)
assert len(seen)==36
publish(root/'pair_translation_result.json', result)
print(len(a)-1,'identical ledger files',len(books),'reconciled books')
