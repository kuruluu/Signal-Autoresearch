"""Resumable read-only historical SIP snapshots, never a latest or order request."""
import json
import sys
from unittest.mock import patch
import quote_source as q
from form4_quote_plan import ROOT,HERE,digest,PLAN

def plan():
    r=json.loads((HERE/'form4_quote_registration.json').read_text())
    a=json.loads((ROOT/'plan.json').read_text())
    assert r['plan']==PLAN and digest(a)==r['packet']
    for f,h in r['files'].items():
        assert digest((HERE/f).read_bytes().replace(b'\r\n',b'\n'))==h
    return a

def collect(check,fetch=False):
    a=plan()
    client=q.src.Alpaca() if fetch else None
    pins={}
    snaps={}
    for i,(d,names) in enumerate(a['schedule'].items()):
        check()
        assert '2022-01-03'<=d<='2023-12-29' and names==sorted(set(names)) and 1<=len(names)<=100
        with patch.object(q,'SYMBOLS',names),patch.object(q,'CACHE',ROOT):
            snaps[d],pins[d]=q.snapshot(d,client)
        if fetch and i%50==0:
            print(i+1,len(pins),flush=True)
    path=ROOT/'digest.txt'
    h=digest(pins)
    if path.exists():
        assert h==path.read_text()
    elif fetch:
        with path.open('x') as f:
            f.write(h)
    else:
        raise ValueError('incomplete snapshots')
    return a,snaps,h

if __name__=='__main__':
    import sqlite3
    import thermal
    state=HERE/'state'
    guard=thermal.Guard(state)
    db=sqlite3.connect((state/'lab.db').as_uri()+'?mode=ro',uri=True)
    def check():
        if (guard.marker.exists() or guard.sample()[0] not in ('cool','warm') or
                db.execute("select value from settings where name='mode'").fetchone()[0]!='run'):
            raise RuntimeError('pause or thermal cooldown')
    print(collect(check,sys.argv[1:]==['--fetch'])[2])
