"""Frozen timing overlay. Funded simulation adapted from translation.simulate."""
import etf_omission as om
from etf_omission import tr,np,json,sqlite3,observe
from translation import weights,targets,annual,ledger,bisect_right
from publish_result import publish

@observe
def simulate(data,t,scores,policy,bps,*,oracle_days=None,returns=None,model,signal):
    assert model in ('normal','blanket','select','miss','retain4') and oracle_days is None
    deferred=0
    _,days,o,c,events=data[:5]
    if len(scores)!=len(t) or not np.all(np.diff(t)==5) or bps not in (0,5,15):
        raise ValueError("decision schedule or cost")
    plans={}
    prior=np.zeros(9)
    for day,row in zip(t,scores):
        prior=weights(row,policy,prior)
        plans[day+1]=(prior,signal[len(plans)])
    start,end=t[0]+1,t[-1]+6
    mid=start+(end-start)//2
    cost=bps/10000
    cash=10000.
    held=np.zeros(9,dtype=int)
    unsettled={}
    equity=[cash]
    boundaries=[cash]
    if oracle_days is not None and (oracle_days not in (0,2) or bps or policy!="top3"):
        raise ValueError("diagnostic sizing only")
    idle=[]
    dollars=turns=0.
    missed=0
    name=f"{model}-{policy}-{bps}bp" if oracle_days is None else f"{model}-oracle{oracle_days}"
    h=ledger.book(data,name,cost,0 if oracle_days==0 else 2)
    for i in range(start,end+1):
        if h: h.day(i)
        for j,pay,rate in events.get(days[i],()):
            when=bisect_right(days,pay)
            unsettled[when]=unsettled.get(when,0.)+held[j]*rate
        cash+=unsettled.pop(i,0.)
        if i in plans:
            w,ranking=plans[i]
            prev=c[i-1]
            target=targets(w,prev,held,equity[-1],policy,i==start)
            delay=(held>0)&(target==0)
            if model in ('select','miss'):
                delay &= weights(ranking,'top3',None)>0
            elif model!='blanket':
                delay[:]=False
            deferred+=int(delay.sum())
            release=i+(3 if model=='miss' else 2)
        if i==end:
            target=np.zeros(9,dtype=int)
        limit=np.floor(c[i-1]*102+1e-9)/100
        available=cash
        orders=target-held
        if i<release and i!=end:
            orders[delay]=0
        if oracle_days is not None:
            if oracle_days==0:
                cash+=float(np.maximum(-orders,0)@o[i])
                available=cash
            limit=o[i]
        for j in range(9):
            if orders[j]>0:
                unit=limit[j]*(1+cost)
                orders[j]=min(orders[j],int(available//unit))
                available-=orders[j]*unit
        if i>start and i in plans and oracle_days is None:
            boundaries.append(float(cash+sum(unsettled.values())+held@o[i]))
        for j,qty in enumerate(orders.tolist()):
            if not qty:
                continue
            px=o[i,j]
            if oracle_days is None and qty>0 and px>=limit[j]:
                if h: h.order(i,j,qty,px,limit[j],True)
                missed+=qty
                continue
            gross=abs(qty)*px
            dollars+=gross
            turns+=gross/equity[-1]
            if qty<0:
                if oracle_days!=0:
                    unsettled[i+2]=unsettled.get(i+2,0.)+gross*(1-cost)
            else:
                cash-=gross*(1+cost)
            if h: h.order(i,j,qty,px,limit[j] if oracle_days is None else '')
            held[j]+=qty
        if min(cash,available,held.min()) < -1e-8:
            raise ValueError("unfunded order")
        equity.append(float(cash+sum(unsettled.values())+held@c[i]))
        if i<end:
            idle.append((cash+sum(unsettled.values()))/equity[-1])
    if h: h.finish(equity[-1])
    if held.any():
        raise ValueError("terminal holdings")
    if oracle_days is not None:
        return annual(equity[-1]/10000,end-start)
    boundaries.append(equity[-1])
    midpoint=boundaries[len(t)//2]
    if returns is not None:
        returns.extend(np.diff(np.log(boundaries)).tolist())
    return dict(deferred=deferred,cagr=annual(equity[-1]/10000,end-start),ending=equity[-1],
                halves=[annual(midpoint/10000,mid-start),annual(equity[-1]/midpoint,end-mid)],
                drawdown=float(max(1-equity/np.maximum.accumulate(equity))),
                turnover=float(dollars),fees=float(dollars*cost),missed=missed,
                traded_nav_per_year=float(turns*252/(end-start)),idle=float(np.mean(idle)))

def paired(x,check):
    assert x.shape==(170,2)
    rng=np.random.default_rng(819)
    hits=np.zeros(2)
    for i in range(40):
        if i%5==0:
            check()
        starts=rng.integers(170,size=(500,22,1))
        ix=((starts+np.arange(8))%170).reshape(500,-1)[:,:170]
        hits+=(x[ix].mean(1)>=2*x.mean(0)-1e-12).sum(0)
    return np.minimum(1,2*(hits+1)/20001).tolist()

def run():
    check=tr.idle_check()
    check()
    db=sqlite3.connect((tr.HERE/'state/lab.db').as_uri()+'?mode=ro',uri=True)
    frozen=json.loads((tr.HERE/'translation_result.json').read_text())
    k='day_reversal'
    trial=frozen['studies'][k]['trial']
    reg=json.loads(db.execute('select registration from experiments where id=?',(trial,)).fetchone()[0])
    assert reg['kind']==k and reg['protocol']==tr.panel.PROTOCOL
    data=tr.panel.panel()
    days=data[1]
    assert days[-1]<'2024' and not tr.panel.audit(data)['exclusions']
    t=np.arange(next(i for i,d in enumerate(days) if d>='2019'),len(days)-21,5)
    y=tr.panel.labels(data[2],data[6],t,5)
    preds=om.predict(data,t,y,np.arange(9),{k:reg},check)
    t=t[78:]
    assert len(t)==170 and days[t[0]+1]==frozen['first'] and days[t[-1]+6]==frozen['last']
    out={}
    with ledger.capture('delayed_exit') as records:
        spy=tr.preopen.passive(data,t)
        np.testing.assert_allclose(spy['ending'],frozen['spy']['ending'])
        for b in ('5','15'):
            books=out[b]={}
            paths={}
            for model in ('normal','blanket','select','miss','retain4'):
                check()
                policy='retain4' if model=='retain4' else 'top3'
                path=[]
                book=simulate(data,t,preds['control'],policy,int(b),returns=path,model=model,signal=preds[k])
                om.reconcile(records[-1],book,None)
                if model in ('normal','retain4'):
                    ref=frozen['control'][policy][b]
                    for field in ('ending','turnover','drawdown','fees','missed','cagr'):
                        np.testing.assert_allclose(book[field],ref[field],atol=1e-9,rtol=1e-10)
                paths[model]=np.asarray(path)
                np.testing.assert_allclose(np.exp(sum(path))*10000,book['ending'])
                books[model]=book
            sel=books['select']
            books['gates']=dict(beats_controls=all(sel['cagr']>books[m]['cagr'] for m in ('normal','blanket','retain4')),
                halves=all(a>b0 for a,b0 in zip(sel['halves'],books['normal']['halves'])),
                turnover=sel['turnover']<frozen['studies'][k]['full']['top3'][b]['turnover'],
                stress=books['miss']['cagr']>books['normal']['cagr'])
    p=paired(np.column_stack([paths['select']-paths[m] for m in ('normal','blanket')]),check)
    passed=all(all(v['gates'].values()) for v in out.values()) and max(p)<=.05 and out['15']['select']['cagr']>spy['cagr']
    check()
    publish(tr.HERE/'delayed_exit_result.json',dict(books=out,spy=spy,adjusted=p,screen=passed,promotion=False))

def test():
    from types import SimpleNamespace
    import tempfile
    prices=np.full((15,9),100.)
    data=(SimpleNamespace(SYMBOLS=list('ABCDEFGHI')),list(range(15)),prices,prices,{})
    base=np.array([[9,8,7,6,5,4,3,2,1],[6,8,7,9,5,4,3,2,1]])
    t=np.array([1,6])
    with tempfile.TemporaryDirectory() as temp:
        with ledger.capture('test',tr.Path(temp)) as records:
            for model,day in [('normal',7),('select',9),('miss',10),('blanket',9)]:
                book=simulate(data,t,base,'top3',15,model=model,signal=base[::-1])
                orders=records[-1].tables['orders']
                assert next(o['session'] for o in orders if o['symbol']=='A' and o['side']=='sell')==day
                om.reconcile(records[-1],book,None)
    print('synthetic exits verified')

if __name__=='__main__':
    import sys
    if not __debug__:
        raise RuntimeError('requires assertions')
    if sys.argv[1:]==['--historical']:
        run()
    else:
        test()
