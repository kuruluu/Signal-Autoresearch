"""Local reading progress and source-grounded chain audit."""
import hashlib,json,sqlite3
from pathlib import Path
import paper_inbox as inbox

def inspect(db,verify=False):
    output=[]
    for p in db.execute('select * from papers order by rowid'):
        m=json.loads(p['meta'])
        if verify:
            assert hashlib.sha256((inbox.BOX/m['file']).read_bytes()).hexdigest()==p['id']
        jobs=list(db.execute('select * from work where paper=? order by id',(p['id'],)))
        leaves=set()
        processed=set()
        results={}
        issues=[]
        cards={}
        caveats=[]
        for row in jobs:
            body=json.loads(row['body'])
            kind=row['kind']
            if kind=='read':
                leaves.add(row['id'])
                for page,text in body:
                    if 'proprietary' in text.lower() and len(caveats)<8:
                        caveats.append([page,text])
            if row['error']:
                issues.append([row['id'],row['error']])
            if row['result'] is None:
                continue
            val=json.loads(row['result'])
            assert val['promotion'] is False
            if kind in ('read','preview'):
                assert [val['page'],val['evidence']]==body[int(val['line'])-1]
                assert 1<=val['page']<=p['pages']
                if val['type']=='method' and any(word in val['evidence'].lower()
                    for word in ('we find','we show empirically','results show')):
                    issues.append([row['id'],'check method vs result classification'])
                if val['type']=='other':
                    issues.append([row['id'],'no direct evidence selected'])
                if kind=='read':
                    processed.add(row['id'])
                    results[row['id']]=[row['id']]
                else:
                    cards['preview']=val
            else:
                assert val['children']==body
                results[row['id']]=[k for child in body for k in results[child]]
                if kind=='brief':
                    chain=results[row['id']]
                    assert sorted(leaves)==sorted(chain) and processed==leaves
                    for field in ('timing','control','hypothesis'):
                        if val[field].strip(' .').lower() in ('unknown','none','other','n/a','na','insufficient'):
                            issues.append([row['id'],'unresolved '+field])
                    if body and val['timing'].strip()==f"{body[0]}-{body[-1]}":
                        issues.append([row['id'],'timing matches child IDs'])
                    if row['id']==1775 and val.get('missing','').strip().lower()=='nsf data':
                        issues.append([row['id'],'check funding acknowledgement on page 74 against inputs on page 5'])
                    cards['brief']=val
            if val.get('missing','').lower().strip(' .') in ('unknown','none','na','other','n/a'):
                issues.append([row['id'],'unresolved missing inputs'])

        output.append(dict(doi=p['doi'],prior=m.get('prior'),title=m['title'],source=m['url'],
            sha256=p['id'],pages=p['pages'],weak_pages=json.loads(p['weak']),
            packets=len(leaves),read=len(processed),issues=issues,proprietary_mentions=caveats,**cards))
    return output

def run():
    db=sqlite3.connect((inbox.ROOT/'reading.db').as_uri()+'?mode=ro',uri=True)
    db.row_factory=sqlite3.Row
    db.execute('BEGIN')
    rows=inspect(db,True)
    status=inbox.status(db)
    path=inbox.ROOT/'progress.json'
    path.with_suffix('.tmp').write_text(json.dumps(dict(status=status,papers=rows),indent=2))
    path.with_suffix('.tmp').replace(path)
    print(status)
    for r in rows:
        if r['read'] or r['prior'] or r['issues']:
            print(r['doi'],r['read'],r['packets'],r['issues'][:2],
                  'brief' if 'brief' in r else 'preview' if 'preview' in r else 'pending')
if __name__=='__main__':
    run()
