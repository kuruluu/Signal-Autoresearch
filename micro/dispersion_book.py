"""Sector concentration overlay using the frozen funded ETF simulator."""
import json
import types
import numpy as np
import dispersion_transfer as dt
import translation as tr
import panel
import ledger
import selloff_book as sb


def allocation(row, policy, prior):
    if policy != "rank" or row.shape != (9,) or not np.all(row>=0) or not np.isclose(row.sum(),1):
        raise ValueError("invalid weights")
    return row


def setup(check):
    z,_,_,test,clean,days,_,dates = dt.inputs(check)
    own,y = z[0]
    alert = own[test,1] > np.array([np.quantile(y[:i-5],.75) for i in test])
    assert alert.sum() == 75
    data = panel.panel()
    p,ds,o,_,_,_,cash,_ = data
    assert list(p.SYMBOLS) == sorted(p.SYMBOLS) and ds[-len(days):] == days
    t = dates+len(ds)-len(days)
    gross = (o[1:]+np.diff(cash,axis=0))/o[:-1]
    scores = np.array([gross[i-126:i].prod(0) for i in t])
    top = np.array([tr.weights(x,"top3",None) for x in scores])
    equal = np.full_like(top,1/9)
    plans = dict(top=top,equal=equal,constant=.85*top+.15*equal,
                 alert=np.where(alert[:,None],.5*(top+equal),top))
    # Private function namespace substitutes only weight decoding. "rank"
    # retains the engine's whole-share floor sizing for fractional targets.
    original = tr.simulate.__wrapped__
    replay = types.FunctionType(original.__code__,dict(original.__globals__,weights=allocation))
    replay.__kwdefaults__ = original.__kwdefaults__
    return data,t,scores,plans,original,replay,alert,clean


def run(check):
    data,t,scores,plans,original,replay,_,_ = setup(check)
    ds = data[1]
    rows = sb.ot.src.load()[0]
    rows = [r for r in rows if ds[t[0]] <= r["t"][:10] <= ds[t[-1]+6]]
    times = [r["t"][:10] for r in rows]
    assert times == ds[t[0]:t[-1]+7]
    op,cl = np.array([[r["o"],r["c"]] for r in rows],float).T
    dividends = np.array([data[-1]["dividends"].get(d,0.) for d in times])
    out = {}
    for bp in (5,15):
        check()
        ref = original(data,t,scores,"top3",bp,model="reference")
        books,paths = {},{}
        for name,plan in plans.items():
            paths[name] = []
            books[name] = replay(data,t,plan,"rank",bp,model=name,returns=paths[name])
        assert books["top"] == ref
        for name,values in paths.items():
            assert len(values) == len(t)
            books[name]["tracking"] = float(np.std(np.subtract(values,paths["equal"]),ddof=1)*np.sqrt(252/5))
        a = books["alert"]
        books["passes"] = all(a["tracking"] <= .9*b["tracking"] and
                              a["drawdown"] <= b["drawdown"] and a["cagr"] >= b["cagr"]-.01
                              for b in (books["top"],books["constant"]))
        books["spy"] = sb.simulate(times,op,cl,dividends,None,bp,True)
        out[str(bp)] = books
    check()
    return out


if __name__ == "__main__":
    with ledger.capture("dispersion-book"):
        report = run(tr.idle_check())
    path = tr.HERE/"dispersion_book_result.json"
    if path.exists() and json.loads(path.read_bytes()) != report:
        raise ValueError("replay drift")
    path.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    for bp,books in report.items():
        print(bp,books["passes"])
        for k,v in books.items():
            if isinstance(v,dict):
                print(k,[round(v.get(col,0),5) for col in ("tracking","drawdown","cagr","fees")])
