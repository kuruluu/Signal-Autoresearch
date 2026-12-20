"""Recheck three live briefs against their frozen inputs without reading market outcomes."""
import json
from verify_live_paper import ro,ROOT,verify
from pathlib import Path

def sequences(months):
    groups=[]
    for m in sorted(set(months)):
        if not groups or m-groups[-1][-1]>2:
            groups.append([])
        groups[-1].append(m)
    return groups

def run():
    db=ro(ROOT/'reading.db')
    verified=verify()
    assert {1725,1747,1775} <= {r['job'] for r in verified['receipts']}
    def evidence(job,words):
        paper,raw=db.execute('select paper,result from work where id=?',(job,)).fetchone()
        passages=[(n,t.lower()) for b, in db.execute("select body from work where paper=? and kind='read'",(paper,)) for n,t in json.loads(b)]
        pages={q:sorted({n for n,t in passages if q in t}) for q in words}
        assert all(pages.values())
        return json.loads(raw),pages
    insider,p1=evidence(1747,['one-month long gaps','consecutive trading months','first trade month'])
    assert insider['timing']=='1744-1746' and insider['children']==[1744,1745,1746]
    assert sequences([4,5,7,10])==[[4,5,7],[10]]
    assert sequences([12,14])==[[12,14]]
    assert sequences([4,5])[-1][-1]==5 and sequences([4,5,7])[-1][-1]==7
    bond,p2=evidence(1775,['nsf graduate','proprietary lists','proprietary version of trace','daily creation and redemption baskets'])
    assert 'NSF' in bond['missing'] and p2['nsf graduate']==[74]
    tail,p3=evidence(1725,['whenever the mid-price','non-overlapping intervals'])
    assert tail['timing']=='unknown'
    def event_clock(prices):
        return [x for i,x in enumerate(prices) if not i or x!=prices[i-1]]
    a,b=[100,100,101,101,102],[100,101,102,102,102]
    assert event_clock(a)==event_clock(b) and a[1]!=b[1]
    return [
        dict(cycle=1,job=1747,pages=p1,issue='Child IDs used as timing. End of insider sequence requires two silent months plus disclosure lag.',decision='Exclude retrospective endpoints from executable tests. Require insider identity and as-of filing availability.'),
        dict(cycle=2,job=1775,pages=p2,issue='NSF is funding, not a required dataset.',decision='Exact replication needs participant lists, identified dealer TRACE and daily baskets. Remains blocked.'),
        dict(cycle=3,job=1725,pages=p3,issue='Clock-time samples cannot recover price-change event time.',decision='Reject sparse quote snapshots for exact replication. Require full ordered midquote changes. Risk research only.')]
if __name__=='__main__':
    out=run()
    dest=Path(__file__).with_name('brief_falsification_result.json')
    if dest.exists():
        assert json.loads(dest.read_text())==out
    else:
        dest.write_text(json.dumps(out,indent=2)+'\n')
    print([v['pages'] for v in out])
