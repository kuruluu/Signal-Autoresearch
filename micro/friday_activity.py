"""Within-week and rolling forecast tests. No execution inference."""
import json
from datetime import date, timedelta
import numpy as np
import panel
import translation as tr


def ordinary(d):
    return d.day<25 and not 15<=d.day<=21


def contrast(x,ix):
    return (x[ix]-sum(x[ix-j] for j in (1,2,3))/3).mean(1)


def assess(v,dates,base=None):
    n = len(v)
    assert n>=50 and np.isfinite(v).all()
    ix = ((np.random.default_rng(871).integers(n,size=(5000,(n+7)//8,1))
          +np.arange(8))%n).reshape(5000,-1)[:,:n]
    draws = v[ix].mean(1)
    p = min(1.,float(4*(1+(draws>=2*v.mean()).sum())/5001))
    denom = np.ones(n) if base is None else base
    groups = [np.arange(n),*np.array_split(np.arange(n),2),np.array([d.year!=2020 for d in dates])]
    gains = [float(v[g].mean()/denom[g].mean()) for g in groups]
    return dict(n=n,estimate=gains[0],halves=gains[1:3],ex2020=gains[3],adjusted_p=p,
                passes=min(gains)>0 and p<=.05 and (base is None or gains[0]>=.01))


def forecast(x,dates,fridays):
    residual = np.zeros_like(x)
    for i in range(20,len(x)):
        residual[i] = x[i]-x[i-20:i].mean(0)
    base,aug = [],[]
    for i in fridays:
        assert i>=272
        obs = [j for j in range(i-252,i) if dates[j].weekday()==4 and
               ordinary(dates[j])==ordinary(dates[i])]
        assert len(obs)>=10 and max(obs)<i
        offset = residual[obs].mean(0)
        if i in (fridays[0],fridays[-1]):
            for k in range(x.shape[1]):
                ref = sum(x[j,k]-sum(x[j-20:j,k])/20 for j in obs)/len(obs)
                assert abs(offset[k]-ref)<1e-10
        base.append(np.mean(residual[i]**2))
        aug.append(np.mean((residual[i]-offset)**2))
    return np.array(base), np.array(aug)


def run(check):
    check()
    p,ds,_,_,_,inputs,*_ = panel.panel()
    bars = p.load(panel.DATA/"p06_sector_feasibility_bars.json",panel.BARS)
    rows = [bars[s][-len(ds):] for s in p.SYMBOLS]
    assert all([r["t"][:10] for r in col]==ds for col in rows)
    counts = np.array([[r["n"] for r in col] for col in rows],float).T
    dates = list(map(date.fromisoformat,ds))
    fri = [i for i,d in enumerate(dates) if d.year>=2019 and d.weekday()==4]
    weeks = np.array([i for i in fri if dates[i]-dates[i-4]==timedelta(days=4)
                      and not any((d.month,d.day) in ((7,3),(12,24)) for d in dates[i-4:i+1])])
    regular = np.array([ordinary(dates[i]) for i in weeks])
    third = np.array([15<=dates[i].day<=21 for i in weeks])
    control = np.zeros_like(counts)
    np.testing.assert_array_equal(contrast(control,weeks),0)
    control[fri] = .2
    np.testing.assert_allclose(contrast(control,weeks),.2)
    out = {}
    for key,raw in (("count",counts),("volume",inputs["volume"])):
        check()
        assert np.isfinite(raw).all() and raw.min()>0
        x = np.log(raw)
        v = contrast(x,weeks)
        b,a = forecast(x,dates,fri)
        out[key] = dict(ordinary=assess(v[regular],[dates[i] for i in weeks[regular]]),
                        complete=[len(v),float(v.mean())],third=[int(third.sum()),float(v[third].mean())],
                        forecast=assess(b-a,[dates[i] for i in fri],b),
                        baseline=float(b.mean()),augmented=float(a.mean()))
    check()
    return out


if __name__=="__main__":
    report = run(tr.idle_check())
    dest = tr.HERE/"friday_activity_result.json"
    if dest.exists() and json.loads(dest.read_bytes())!=report:
        raise ValueError("replay drift")
    dest.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    print(report)
