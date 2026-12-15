"""Paired expanding dispersion forecasts with fully matured labels."""
import json
import numpy as np
import panel
import direction_transfer as dt
import translation


def meanlog(x, a, b):
    s = np.r_[0., x.cumsum()]
    return np.log(np.maximum((s[b]-s[a])/(b-a), 1e-12))


def features(x, t):
    return np.column_stack([meanlog(x, t-h, t) for h in (5,20)])


def losses(x, y, t, decisions):
    out = []
    for i in decisions:
        end = np.searchsorted(t, t[i]-6, side="right")
        assert end >= 200 and t[end-1]+6 == t[i] and t[end]+6 > t[i]
        def error(k):
            beta = np.linalg.lstsq(x[:end,:k], y[:end], rcond=None)[0]
            return (y[i]-x[i,:k]@beta)**2
        out.append([error(5),error(7)])
    return np.array(out)


def controls():
    rng = np.random.default_rng(865)
    x = np.column_stack([np.ones(700),rng.normal(size=(700,6))])
    t = np.arange(700)
    test = np.arange(220,700,5)
    y = x[:,1]+rng.normal(size=700)
    a,b = losses(x,y,t,test).mean(0)
    assert abs(1-b/a) < .1
    a,b = losses(x,y+x[:,5],t,test).mean(0)
    assert b < .75*a
    prior = losses(x,y,t,test[:1])
    y[test[0]-5:test[0]] += 1000
    np.testing.assert_array_equal(prior,losses(x,y,t,test[:1]))


def inputs(check):
    check()
    controls()
    sector = panel.panel()
    style = dt.cohort()[0]
    days = style[1]
    assert sector[1][-len(days):] == days and days[-1] < "2024"
    spy = style[-1]
    o = np.array([spy["opens"][d] for d in days])
    div = np.array([spy["dividends"].get(d,0.) for d in days])
    market = ((o[1:]+div[1:])/o[:-1]-1)**2
    t = np.arange(20,len(days)-6)
    start = next(i for i,d in enumerate(days) if d >= "2019")
    test = np.arange(start-20,len(t),5)
    dates = t[test]
    clean = np.array([all(d[:4] != "2020" for d in days[i:i+7]) for i in dates])
    z = []
    for data in (sector,style):
        check()
        assert not panel.audit(data)["exclusions"]
        price, cash = [data[k][-len(days):] for k in (2,6)]
        r = (price[1:]+np.diff(cash,axis=0))/price[:-1]-1
        v = r.var(1)
        y = meanlog(v,t+1,t+6)
        for i, target in zip(dates,y[test]):
            total = 0.
            for j in range(i+1,i+6):
                returns = [(price[j+1,k]-price[j,k]+cash[j+1,k]-cash[j,k])/price[j,k] for k in range(9)]
                total += sum((a-sum(returns)/9)**2 for a in returns)/9
            assert abs(target-np.log(max(total/5,1e-12))) < 1e-8
        z.append((features(v,t),y))
    return z, market, t, test, clean, days, start, dates


def run(check):
    z, market, t, test, clean, days, start, dates = inputs(check)
    out = {}
    for j,key in enumerate(("sector","style")):
        check()
        x = np.column_stack([np.ones(len(t)),z[j][0],features(market,t),z[1-j][0]])
        base, aug = losses(x,z[j][1],t,test).T
        diff = base-aug
        n = len(diff)
        rng = np.random.default_rng(864)
        ix = ((rng.integers(n,size=(5000,(n+7)//8,1))+np.arange(8))%n).reshape(5000,-1)[:,:n]
        draws = diff[ix].mean(1)
        p = min(1.,float(2*(1+(draws >= 2*diff.mean()).sum())/5001))
        halves = [float(diff[g].mean()/base[g].mean()) for g in np.array_split(np.arange(n),2)]
        gain = float(diff.mean()/base.mean())
        ex = float(diff[clean].mean()/base[clean].mean())
        out[key] = dict(n=n, first=days[start], last=days[dates[-1]], baseline=float(base.mean()),
                        augmented=float(aug.mean()), reduction=gain, halves=halves,
                        excluding2020=ex, adjusted_p=p,
                        passes=gain>=.01 and min(*halves,ex)>0 and p<=.05)
    check()
    return out


if __name__ == "__main__":
    result = run(translation.idle_check())
    path = translation.HERE/"dispersion_transfer_result.json"
    if path.exists() and json.loads(path.read_bytes()) != result:
        raise ValueError("replay drift")
    path.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print(result)
