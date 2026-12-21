"""Attach pre-reservation demand to funded translation captures, after simulation."""
from types import FunctionType
from functools import wraps

def observe(fn):
    env=fn.__globals__
    @wraps(fn)
    def run(data,t,*args,**kwargs):
        records=env['ledger'].active.get()
        if records is None or data[0] is None:
            return fn(data,t,*args,**kwargs)
        assert kwargs.get('oracle_days') is None
        decisions=[]
        def targets(w,prev,held,nav,policy,initial):
            target=env['targets'](w,prev,held,nav,policy,initial)
            decisions.append((target-held).copy())
            return target
        local=FunctionType(fn.__code__,dict(env,targets=targets),argdefs=fn.__defaults__)
        local.__kwdefaults__=fn.__kwdefaults__
        before=len(records)
        result=local(data,t,*args,**kwargs)
        assert len(records)==before+1 and len(decisions)==len(t)
        book=records[-1]
        orders=[r for r in book.tables['orders'] if r['side']=='buy']
        submitted={(r['session'],r['symbol']):r for r in orders}
        assert len(submitted)==len(orders)
        log=book.tables['intents']=[]
        for idx,delta in zip(t,decisions):
            start=int(idx)+1
            for j,q in enumerate(delta):
                if q<=0:
                    continue
                symbol=book.symbols[j]
                left=int(q)
                ref=float(data[2][start,j])
                for lag in range(5):
                    day=book.days[start+lag]
                    order=submitted.pop((day,symbol),{})
                    requested=int(order.get('requested',0))
                    filled=int(order.get('filled',0))
                    assert 0<=filled<=requested<=left
                    log.append(dict(symbol=symbol,scheduled=book.days[start],session=day,
                        lag=lag,scheduled_open=ref,outstanding=left,
                        cash_limited=left-requested,submitted=requested,
                        rejected_at_limit=requested-filled,filled=filled,
                        price=order.get('price',''),expired=(left-filled if lag==4 else 0)))
                    left-=filled
                    if not left:
                        break
        assert not submitted
        book.summary.update(intended=sum(x['outstanding'] for x in log if not x['lag']),
                            expired=sum(x['expired'] for x in log))
        assert book.summary['intended']==book.summary['expired']+sum(x['filled'] for x in log)
        return result
    return run
