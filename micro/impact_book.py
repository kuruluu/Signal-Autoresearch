"""Frozen model comparison on offset sessions. No submitted orders."""
import csv
import json
import sys
import math
import numpy as np
import ledger
import impact_rank_v2 as parent
from source_intake import HERE,digest
from stock_revisit import bounded
from stock_reversal import unit_rank

PLAN="""Viewed 2022/23 separately. Prior grid universe at i-1, decision i at
20:00 ET (one session later than impact_rank_v2). Require current $5 close,
positive bar inputs and no known structural action in 21 sessions, >=16 peers.
Same ten ranked controls plus or minus the signed-volume rank. Pooled ridge
on within-cell unit ranks, penalty 10, expanding within year after 16 dates.
Train on mature observed labels only. Compare tomorrow open-close rank IC,
unknown outcomes bounded. Equal sector-date weights. Both years require
lower delta IC >=.005, both halves and all sector omissions positive, positive
after removing best three dates, circular 4-date bootstrap centered one-sided
p x2 <=.05 (5000 seed 411), positive feature coefficient and >=30 test dates.
One top name per sector, simple reversal and session SPY controls. Whole shares
sized from decision close, limit-on-open +3% rounded down to cent, market on
close on filled names. Block unresolved held exits. Cash $10k each scenario,
no leverage, positions flat daily, no dividend entitlement. Settlement T+2,
five sessions between trades. All-in spread/slippage/fee proxies 0,5,15 bps
each side with zero separate commission. Stress one session delayed round
trip. Require 15bp incremental and absolute gains vs cash, controls in each
year, both timings. Diagnostic only, no intraday quote or depth guarantees.
No promotion without new data, broader selection correction and funded review."""
REG=HERE/'impact_book_registration.json'
OUT=HERE/'impact_book_result.json'

def spec():
    return dict(plan=PLAN,parent=digest(parent.spec()),prior=digest(json.loads(parent.OUT.read_text())),
                code={f:digest((HERE/f).read_bytes().replace(b'\r\n',b'\n')) for f in ('impact_book.py','ledger.py')})

def design(x,market):
    c,v,n=x.transpose(2,0,1)
    r=c[:,1:]/c[:,:-1]-1
    e=r[:,-1]-market
    sign=np.sign(e)
    adv=(c*v)[:,1:-1].mean(1)
    shock=np.log(c[:,-1]*v[:,-1]/adv)
    z=[sign,r[:,-1],abs(e),sign*e**2,shock,adv,r[:,:-1].std(1),c[:,-1]/c[:,-21],
       c[:,-1]/c[:,-6],n[:,-1]/n[:,1:-1].mean(1),-sign*shock]
    a=np.column_stack([unit_rank(u) if np.ptp(u)>0 else np.zeros(len(e)) for u in z])
    if np.ptp(z[-1])>0:
        np.testing.assert_allclose(a[:,-1],parent.signal(c,v,n,market)[0])
    return a

def fit(train,alt):
    a=np.vstack([x for x,y in train])
    b=np.concatenate([y for x,y in train])
    if alt:
        return [np.linalg.lstsq(np.vstack([a[:,:k],np.eye(k)*np.sqrt(10)]),
                                np.r_[b,np.zeros(k)],rcond=None)[0] for k in (10,11)]
    u=a.T@a+10*np.eye(11)
    v=a.T@b
    return [np.linalg.solve(u[:k,:k],v[:k]) for k in (10,11)]

def controls():
    rng=np.random.default_rng(41)
    x=rng.normal(size=(600,11))
    noise=rng.normal(size=600)
    for k in (0,1):
        sample=[(x,noise+k*x[:,-1])]
        a,b=fit(sample,False)
        for z,t in zip((a,b),fit(sample,True)):
            np.testing.assert_allclose(z,t,atol=1e-10)
        assert abs(b[-1]-k)<.1

def calc(cells):
    arr=np.array([np.mean(list(day.values()),0) for day in cells])
    d=arr[:,1]-arr[:,0]
    n=len(d)
    assert n>=30
    omit=min(np.mean([np.mean([u[1]-u[0] for k,u in day.items() if k!=g]) for day in cells])
             for g in set.union(*(set(day) for day in cells)))
    halves=[float(z.mean()) for z in np.array_split(d,2)]
    trim=float(np.sort(d)[:-3].mean())
    ix=(np.random.default_rng(411).integers(n,size=(5000,(n+3)//4,1))+np.arange(4))%n
    p=min(1.,2*(1+int((d[ix.reshape(5000,-1)[:,:n]].mean(1)>=2*d.mean()).sum()))/5001)
    return dict(n=n,base_upper=float(arr[:,0].mean()),full_lower=float(arr[:,1].mean()),
                delta=float(d.mean()),halves=halves,trim=trim,omit=float(omit),p=p,
                passed=bool(d.mean()>=.005 and min(*halves,trim,omit)>0 and p<=.05))

def forecast(data,year,spy,check,alt):
    days,bars,eligible,_,actions=data
    start=days.index(year+'-01-03')
    train=[]
    cells=[]
    orders=[]
    beta=[]
    missing=0
    for j,h in enumerate(range(start,len(days)-6,5)):
        check()
        i=h+1
        d=days[i]
        if j:
            assert prev+1<i
        prev=i
        market=spy[d]['c']/spy[days[h]]['c']-1
        if j>=16:
            b,f=fit(train,alt)
            beta.append(float(f[-1]))
        row={}
        picks={'base':[],'full':[],'reversal':[],'spy':['SPY']}
        for g,universe in sorted(eligible[days[h]].items()):
            names=sorted(s for s in universe if bars[s].get(d,{}).get('c',0)>=5
                         and not any(days[i-21]<t<=d and p<=d for t,p,_ in actions.get(s,())))
            if len(names)<16:
                continue
            x=np.array([[(bars[s][t]['c'],bars[s][t]['v'],bars[s][t]['n']) for t in days[i-21:i+1]] for s in names])
            assert np.isfinite(x).all() and x.min()>0
            a=design(x,market)
            if j>=16:
                pred=[a[:,:10]@b,a@f,-a[:,1]]
                for k,v in zip(('base','full','reversal'),pred):
                    picks[k].append(names[int(np.argmax(v))])
            exit_day=days[i+1]
            def label(s):
                r=bars[s].get(exit_day)
                if not r or not r['o'] or not r['c'] or any(t==exit_day for t,_,_ in actions.get(s,())):
                    return np.nan
                return r['c']/r['o']-1
            y=np.array([label(s) for s in names])
            ok=np.isfinite(y)
            missing+=int((~ok).sum())
            if j>=16:
                row[g]=[bounded(unit_rank(pred[0]),y)[1],bounded(unit_rank(pred[1]),y)[0]]
            train.append((a[ok],unit_rank(y[ok])))
        if j>=16:
            assert len(row)>=10
            cells.append(row)
            orders.append((i,picks))
    stats=calc(cells)
    stats.update(unknown=missing,min_beta=min(beta))
    stats['passed']=stats['passed'] and min(beta)>0
    return stats,orders

def simulate(data,spy,year,orders,k,bps,lag):
    days,bars,_,_,actions=data
    symbols=sorted(set(s for i,p in orders for s in p[k]))
    cost=bps/10000
    book=ledger.History(f'{year}_{k}_{bps}_{lag}',cost,days,symbols,{})
    nav=peak=10000.
    dd=0.
    prior=-10
    skipped=0
    for i,picks in orders:
        j=i+lag
        assert j>=prior+2
        prior=j
        book.day(j)
        budget=nav/len(picks[k])
        spent=proceeds=0.
        for s in picks[k]:
            series=spy if s=='SPY' else bars[s]
            limit=math.floor(series[days[i]]['c']*103)/100
            qty=int(budget/(limit*(1+cost)))
            if not qty:
                skipped+=1
                continue
            r=series.get(days[j])
            if not r or not r.get('o') or any(t==days[j] for t,_,_ in actions.get(s,())):
                raise ValueError('unresolved opening order')
            op=r['o']
            idx=symbols.index(s)
            missed=op>limit
            book.order(j,idx,qty,op,limit,missed)
            book.tables['orders'][-1].update(auction='open',decision=days[i])
            if missed:
                continue
            assert r['c']>0
            spent+=qty*op*(1+cost)
            proceeds+=qty*r['c']*(1-cost)
            book.order(j,idx,-qty,r['c'])
            book.tables['orders'][-1].update(auction='close',decision=days[i],open=op)
        assert spent<=nav+1e-7
        nav+=proceeds-spent
        peak=max(peak,nav)
        dd=max(dd,1-nav/peak)
    book.finish(nav)
    return dict(book.summary,drawdown=dd,unaffordable=skipped)

def run(alt):
    check=parent.t.old.translation.idle_check()
    check()
    assert json.loads(REG.read_text())==spec()
    assert json.loads(parent.REG.read_text())==parent.spec()
    path=HERE.parent/'research/replication_first/p118_execution_inputs/SPY_1993_2023.csv'
    assert digest(path.read_bytes())==parent.t.old.SPY
    with path.open() as stream:
        spy={r['date']:dict(o=float(r['open']),c=float(r['close'])) for r in csv.DictReader(stream)}
    report=dict(registration=digest(spec()),promotion=False)
    with ledger.capture('impact_book_replay' if alt else 'impact_book'):
        for year,load in [('2022',parent.t.old.panels.range_2022_panel.load),('2023',parent.t.old.panels.stock_q4.extension)]:
            data,_=load(check)
            stats,orders=forecast(data,year,spy,check,alt)
            print(year,stats,flush=True)
            books={}
            for lag in (1,2):
                check()
                for bps in (0,5,15):
                    books[f'{lag}_{bps}']={k:simulate(data,spy,year,orders,k,bps,lag) for k in orders[0][1]}
            passed=all(b['full']['ending']>max(10000,*[v['ending'] for k,v in b.items() if k!='full'])
                       for name,b in books.items() if name.endswith('_15'))
            report[year]=dict(stats=stats,books=books,execution=passed)
            del data
        check()
        if alt:
            first=json.loads(OUT.read_text())
            for y in ('2022','2023'):
                assert first[y]['books']==report[y]['books']
                for k,v in report[y]['stats'].items():
                    np.testing.assert_allclose(v,first[y]['stats'][k],atol=1e-9)
    if not alt:
        with OUT.open('x') as file:
            file.write(json.dumps(report,indent=2)+'\n')

if __name__=='__main__':
    controls()
    if sys.argv[1]=='register':
        with REG.open('x') as file:
            file.write(json.dumps(spec(),indent=2)+'\n')
    elif sys.argv[1] in ('run','replay'):
        run(sys.argv[1]=='replay')
