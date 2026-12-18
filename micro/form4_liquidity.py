"""Matched event study of 09:35 indicative quoted cost. No orders."""
from collections import Counter,defaultdict
import json
import math
from statistics import fmean
import sys
import numpy as np
from form4_quotes import collect,ROOT,plan
from form4_quote_plan import HERE,digest,base
from dividend_quote_audit import parse
import translation

REG=HERE/'form4_liquidity_code.json'
OUT=HERE/'form4_liquidity_result.json'

def spec():
    return dict(protocol=digest(json.loads((HERE/'form4_quote_registration.json').read_text())),
                code={f:digest((HERE/f).read_bytes().replace(b'\r\n',b'\n')) for f in
                      ('form4_liquidity.py','form4_quotes.py','dividend_quote_audit.py')})

def cost_pairs(before,after,alt):
    pairs=[(a,b) if a is not None and b is not None else None for a,b in zip(before,after)]
    if pairs[0] is None or pairs.count(None)>1:
        return None
    a,b=pairs[0]
    others=[p for p in pairs[1:] if p]
    if alt:
        log=fmean(math.log(y*a/(x*b)) for x,y in others)
        bp=fmean(y+a-x-b for x,y in others)
    else:
        log=fmean(math.log(y/x) for x,y in others)-math.log(b/a)
        bp=fmean(y-x for x,y in others)-(b-a)
    return log,bp

def summarize(rows,calendar,total,alt):
    if not rows:
        return dict(n=0,coverage=0,passed=False,status='no usable events')
    def by_date(skip=None):
        groups=defaultdict(list)
        for d,s,z,b in rows:
            if s!=skip:
                groups[d].append((z,b))
        return {d:[fmean(v) for v in zip(*a)] for d,a in groups.items()}
    day=by_date()
    vals=np.array([day[d] for d in calendar if d in day])
    z,b=vals.T
    n=len(calendar)
    coverage=len(rows)/total
    issuers={s for d,s,_,_ in rows}
    summary=dict(n=len(rows),eligible=total,issuers=len(issuers),dates=len(day),coverage=coverage,
                 mean=float(z.mean()),bps=float(b.mean()),passed=False)
    if coverage<.70 or len(rows)<60 or len(day)<40 or len(issuers)<2:
        return dict(summary,status='coverage blocked',adjusted_p=None)
    dense=np.array([day.get(d,[0.])[0] for d in calendar])
    mask=np.array([d in day for d in calendar])
    ix=(np.random.default_rng(5061).integers(n,size=(5000,(n+9)//10,1))+np.arange(10))%n
    ix=ix.reshape(5000,-1)[:,:n]
    count=mask[ix].sum(1)
    assert count.min()>0
    if alt:
        means=(dense[ix]-mask[ix]*z.mean()).sum(1)/count
        exceed=(means>=z.mean()).sum()
    else:
        exceed=(dense[ix].sum(1)/count>=2*z.mean()).sum()
    p=min(1.,2*(1+int(exceed))/5001)
    halves=[float(v.mean()) for v in np.array_split(z,2)]
    worst=min(fmean(v[0] for v in by_date(s).values()) for s in issuers)
    trim=float(np.sort(z)[:-3].mean())
    passed=bool(z.mean()>=.05 and min(*halves,trim,worst,b.mean())>0 and p<=.05)
    return dict(summary,status='screen only' if passed else 'unsupported',passed=passed,adjusted_p=p,
                halves=halves,trim=trim,omit=worst)

def controls():
    cal=list(range(100))
    for alt in (False,True):
        assert cost_pairs([2,1,1,1],[None,1,1,1],alt) is None
        assert cost_pairs([2,1,1,1],[1,None,None,1],alt) is None
        for v in (1,2):
            z,b=cost_pairs([2,1,1,1],[v,1,None,1],alt)
            assert abs(z-math.log(2/v))<1e-10 and b==2-v
            rows=[(i,i%50,z,b) for i in cal]
            assert summarize(rows,cal,100,alt)['passed']==(v==1)
            assert summarize(rows[:69],cal,100,alt)['status']=='coverage blocked'

def evaluate(a,snaps,year,issuer,alt):
    rows=[]
    stats=defaultdict(Counter)
    total=0
    for d,pre,post,names,excluded in a['groups']:
        if not d.startswith(year):
            continue
        total+=1
        cal=a['calendar'][year]
        assert cal.index(pre)+4==cal.index(d)==cal.index(post)-1
        def costs(t,period):
            out=[]
            for j,s in enumerate(names):
                status,v=snaps[t][s]
                key=('issuer_' if not j else 'peer_')+period
                stats[key][status]+=1
                out.append(v['cost'] if status=='ok' and s not in excluded else None)
            return out
        pair=cost_pairs(costs(pre,'pre'),costs(post,'post'),alt)
        if pair is not None:
            rows.append((d,issuer[names[0]],*pair))
    result=summarize(rows,a['calendar'][year],total,alt)
    result['quotes']={k:dict(counts,invalid_rate=1-counts['ok']/sum(counts.values())) for k,counts in stats.items()}
    return result

def run():
    check=translation.idle_check()
    check()
    assert spec()==json.loads(REG.read_text())
    frozen=json.loads(base.src.CACHE.read_text())
    assert digest(frozen)==base.PIN
    ids={s:c for d,s,c in frozen['events']}
    assert all(ids[s]==c for d,s,c in frozen['events'])
    a,snaps,h=collect(check)
    replay={}
    for d,syms in a['schedule'].items():
        check()
        blocks=json.loads((ROOT/(d+'.json')).read_text())['block']
        replay[d]={}
        for s in syms:
            status,v=parse(d,blocks[s])
            assert status==snaps[d][s][0]
            if v:
                assert abs(v[0]*v[1]-snaps[d][s][1]['cost'])<1e-9
            replay[d][s]=(status,dict(cost=v[0]*v[1]) if v else None)
    result=dict(registration=digest(spec()),snapshots=h,promotion=False)
    for y in ('2022','2023'):
        check()
        first=evaluate(a,snaps,y,ids,False)
        second=evaluate(a,replay,y,ids,True)
        for k,v in first.items():
            if isinstance(v,(dict,str)) or v is None:
                assert second[k]==v
            else:
                np.testing.assert_allclose(second[k],v,rtol=0,atol=1e-9)
        print(y,{k:v for k,v in first.items() if k!='quotes'})
        result[y]=first
    check()
    if OUT.exists():
        assert json.loads(OUT.read_text())==result
    else:
        with OUT.open('x') as stream:
            json.dump(result,stream,indent=2)
            stream.write('\n')

if __name__=='__main__':
    controls()
    if sys.argv[1:]==['register']:
        plan()
        with REG.open('x') as f:
            f.write(json.dumps(spec(),indent=2)+'\n')
    else:
        run()
