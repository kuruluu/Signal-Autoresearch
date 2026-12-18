"""Freeze the wave 05b matches before any new spread requests."""
from collections import defaultdict
from unittest.mock import patch
import json
import source_purchase_v2 as base
from source_intake import HERE,digest
import translation

ROOT=HERE/'state/form4_quotes'
PLAN="""Exploratory disclosure liquidity transfer on the unchanged 350 w05b
matches. Test whether higher relative volume corresponds to LOWER subsequent
quoted cost. At 20 ET decision t, compare 09:35 ET SIP half-spread bps on
t+1 vs t-4, net of the mean change of the same three peers. Require fresh
positive unlocked quotes using quote_source. Keep >=2 peers on both dates
and event stock usable both dates. Exclude pairs spanning structural events.
Require both snapshots within registered year. Positive score = peer log
change minus issuer log change. Equal decision dates. Each year >=70%
coverage of in-year matched events, >=60 usable events, >=40 dates,
mean >=.05 log points, halves and all issuer omissions positive, best 3
dates omitted positive, positive simple bps savings. One-sided centered
10-session circular bootstrap, 5000 draws seed 5061, p x2 <=.05. Missing
coverage blocks inference. Always report invalid quote rates separately.
No tuning, no causal attribution, no trading. A quote is not a fill."""

def freeze():
    check=translation.idle_check()
    check()
    events=json.loads(base.src.CACHE.read_text())
    assert digest(events)==base.PIN
    old=json.loads((HERE/'source_wave05b_result.json').read_text())
    prior=old['tasks']['N.sources1.w05b.purchase.verify']['result']
    assert prior['verified']
    groups=[]
    calendar={}
    schedule=defaultdict(set)
    for y,load in [('2022',base.range_2022_panel.load),('2023',base.stock_q4.extension)]:
        data,_=load(check)
        days,_,_,_,actions=data
        calendar[y]=[d for d in days if d.startswith(y)]
        trace=[]
        original=base.sr.outcome
        def capture(s,start,end,bars,cash,events):
            trace.append((s,start))
            return original(s,start,end,bars,cash,events)
        with patch.object(base.sr,'outcome',capture):
            result=base.year_report(data,y,events['events'],False,check)
        assert result==prior['scores'][y] and len(trace)==12*result['n']
        for j in range(0,len(trace),12):
            block=trace[j:j+12]
            names=[v[0] for v in block[:4]]
            assert len(set(names))==4 and names*3==[v[0] for v in block]
            post=block[0][1]
            i=days.index(post)-1
            assert [v[1] for v in block]==[post]*4+[days[i+2]]*4+[post]*4
            pre=days[i-4]
            if not pre.startswith(y):
                continue
            excluded=[s for s in names if any(pre<t<=post for t,_,_ in actions.get(s,()))]
            groups.append([days[i],pre,post,names,excluded])
            for d in (pre,post):
                schedule[d].update(names)
        del data
    packet=dict(calendar=calendar,groups=groups,schedule={d:sorted(schedule[d]) for d in sorted(schedule)})
    reg=dict(plan=PLAN,parent=prior['registration'],packet=digest(packet),
             files={f:digest((HERE/f).read_bytes().replace(b'\r\n',b'\n')) for f in
                    ('source_purchase_v2.py','quote_source.py','form4_quote_plan.py')})
    check()
    ROOT.mkdir(exist_ok=True)
    for path,item in [(ROOT/'plan.json',packet),(HERE/'form4_quote_registration.json',reg)]:
        if path.exists():
            assert json.loads(path.read_text())==item
        else:
            with path.open('x') as f:
                json.dump(item,f,indent=2)
    print(len(groups),len(schedule),max(map(len,schedule.values())))

if __name__=='__main__':
    freeze()
