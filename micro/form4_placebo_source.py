"""Prior-window negative control using the original four-symbol groups."""
from collections import defaultdict
from unittest.mock import patch
import json
import math
import sqlite3
import sys
import thermal
import form4_quotes as prior
from form4_quote_plan import base,HERE,digest

ROOT=HERE/'state/form4_placebo'
REG=HERE/'form4_placebo_registration.json'
PLAN="""Exploratory falsification only. Same 09:35 SIP snapshots and 350 original
event matches. Use the 343 with both endpoints in year. Compare one nearest
control by absolute log starting half-width within a factor 1.25, ties by
original order. Select using baseline only. Do not substitute for missing
post quotes. Separate negative control exactly 20 sessions earlier in year.
Exclude placebo groups with a qualifying purchase by any member in 10 sessions
before placebo start through placebo end, or truncated lookback. Keep fixed
rosters. Select nearest independently for each window. Signed improvement =
log pre gap minus log post gap, issuer less control. Also report post gap
alone and change in bps. Compare paired event minus placebo and adjust for
starting imbalance by regression on the difference of pre gaps with intercept,
equal date weights. Require >=70% usable pairs of eligible windows, 60 pairs,
40 dates each year. Otherwise descriptive only. Retain prior failures.
If sufficient require positive adjusted improvement >=.05 both halves,
positive bps savings, one-sided centered date block p x2 <=.05, 5000 circular
10-session draws seed 5062. Viewed history, no causal or trade attribution."""

def design():
    a=prior.plan()
    events=json.loads(base.src.CACHE.read_text())
    assert digest(events)==base.PIN
    schedule=defaultdict(set)
    pairs=[]
    for d,pre,post,names,excluded in a['groups']:
        cal=a['calendar'][d[:4]]
        i=cal.index(pre)-20
        if i<10:
            continue
        assert cal[i+25]==post
        if any(s in names and cal[i-10]<=date<=cal[i+5] for date,s,_ in events['events']):
            continue
        pairs.append([d,names[0],cal[i],cal[i+5]])
        # Retain every eligible denominator. Fetch only where the event
        # baseline permits a match, before any post-date selection.
        b=json.loads((prior.ROOT/(pre+'.json')).read_text())['block']
        def width(n):
            if b[n]['status']!='ok' or n in excluded:
                return None
            x=b[n]['last'][0]
            return (x['ap']-x['bp'])/(x['ap']+x['bp'])
        v=width(names[0])
        if not v or not any(width(n) and abs(math.log(v/width(n)))<=math.log(1.25) for n in names[1:]):
            continue
        for t in (cal[i],cal[i+5]):
            schedule[t].update(names)
    return dict(pairs=pairs,schedule={d:sorted(v) for d,v in sorted(schedule.items())})

def spec(a):
    return dict(plan=PLAN,packet=digest(a),source=digest((HERE/'form4_placebo_source.py').read_bytes().replace(b'\r\n',b'\n')),
                parent=digest(json.loads((HERE/'form4_liquidity_result.json').read_text())))

def collect(check,fetch=False):
    a=design()
    assert spec(a)==json.loads(REG.read_text())
    q=prior.q
    client=q.src.Alpaca() if fetch else None
    pins={}
    snaps={}
    for i,(day,names) in enumerate(a['schedule'].items()):
        check()
        assert '2022-01-03'<=day<='2023-12-29' and 0<len(names)<=100
        with patch.object(q,'SYMBOLS',names),patch.object(q,'CACHE',ROOT):
            snaps[day],pins[day]=q.snapshot(day,client)
        if fetch and i%60==0:
            print(i+1,flush=True)
    h=digest(pins)
    pin=ROOT/'digest.txt'
    if not pin.exists() and fetch:
        with pin.open('x') as f:
            f.write(h)
    assert pin.read_text()==h
    return a,snaps,h

if __name__=='__main__':
    if sys.argv[1:]==['register']:
        a=design()
        print(len(a['pairs']),len(a['schedule']))
        with REG.open('x') as f:
            f.write(json.dumps(spec(a),indent=2)+'\n')
    else:
        state=HERE/'state'
        guard=thermal.Guard(state)
        db=sqlite3.connect((state/'lab.db').as_uri()+'?mode=ro',uri=True)
        def check():
            if (guard.marker.exists() or guard.sample()[0] not in ('cool','warm') or
                    db.execute("select value from settings where name='mode'").fetchone()[0]!='run'):
                raise RuntimeError('pause or thermal cooldown')
        print(collect(check,sys.argv[1:]==['--fetch'])[2])
