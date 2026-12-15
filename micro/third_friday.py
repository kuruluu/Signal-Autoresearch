"""Calendar proxy, no derivatives data or broker access."""
from datetime import date,timedelta
import json
import numpy as np
import direction_transfer as dt
from friday_activity import panel,tr


def assess(v,dates,base=None):
    n = len(v)
    assert n>=40 and np.isfinite(v).all()
    ix = ((np.random.default_rng(872).integers(n,size=(5000,(n+2)//3,1))
          +np.arange(3))%n).reshape(5000,-1)[:,:n]
    p = min(1.,float(8*(1+(v[ix].mean(1)>=2*v.mean()).sum())/5001))
    q = np.array([d.month%3==0 for d in dates])
    den = np.ones(n) if base is None else base
    results = [float(v[g].mean()/den[g].mean()) for g in
               [np.arange(n),*np.array_split(np.arange(n),2),~q,q]]
    return dict(n=n,quarter_n=int(q.sum()),all=results[0],halves=results[1:3],
                nonquarter=results[3],quarter=results[4],adjusted_p=p,
                passes=p<=.05 and min(results[:4])>0 and (base is None or results[0]>=.01))


def study(x,dates):
    observed = [i for i,d in enumerate(dates) if i>=20 and d.weekday()==4 and 15<=d.day<=21]
    pairs,scored,delta,base,aug = [],[],[],[],[]
    lookup = {d:i for i,d in enumerate(dates)}
    def residual(i):
        return x[i]-x[i-20:i].mean(0)
    for k,i in enumerate(observed):
        if dates[i].year<2019:
            continue
        j = lookup.get(dates[i]-timedelta(days=7))
        if j is not None:
            pairs.append(dates[i])
            delta.append((x[i]-x[j]).mean())
        if k>=10:
            history = observed[k-10:k]
            assert len(history)==10 and max(history)<i
            offset = np.mean([residual(j) for j in history],axis=0)
            scored.append(dates[i])
            base.append(np.mean(residual(i)**2))
            aug.append(np.mean((residual(i)-offset)**2))
    b = np.array(base)
    return dict(paired=assess(np.array(delta),pairs),
                forecast=assess(b-np.array(aug),scored,b))


def run(check):
    check()
    sector = panel.panel()
    style = dt.cohort()[0]
    days = style[1][1:]
    assert days == sector[1][-len(days):] and days[-1] < "2024"
    dates = list(map(date.fromisoformat,days))
    bars = sector[0].load(panel.DATA/"p06_sector_feasibility_bars.json",panel.BARS)
    out = {}
    for name,data in (("sector",sector),("style",style)):
        check()
        if name=="style":
            bars = {}
            for group in (dt.src.SYMBOLS[:5],dt.src.SYMBOLS[5:]):
                bars.update(dt.src.batch(group,"bars")[0])
        rows = [bars[s][-len(days):] for s in data[0].SYMBOLS]
        assert all([r["t"][:10] for r in col]==days for col in rows)
        for field in ("n","v"):
            raw = np.array([[r[field] for r in col] for col in rows],float).T
            assert np.isfinite(raw).all() and raw.min()>0
            if field=="v":
                np.testing.assert_array_equal(raw,data[5]["volume"][-len(days):])
            out[name+"_"+field] = study(np.log(raw),dates)
    check()
    return out


if __name__=="__main__":
    report = run(tr.idle_check())
    dest = tr.HERE/"third_friday_result.json"
    if dest.exists() and json.loads(dest.read_bytes())!=report:
        raise ValueError("replay drift")
    dest.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    print(report)
