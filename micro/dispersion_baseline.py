"""Decompose the comparator used in dispersion_transfer."""
import json
import numpy as np
import dispersion_transfer as dt


def predict(x, y, i, end):
    a, b = x[:end], y[:end]
    pred = x[i] @ np.linalg.lstsq(a, b, rcond=None)[0]
    ref = x[i] @ np.linalg.solve(a.T@a, a.T@b)
    np.testing.assert_allclose(pred, ref, atol=1e-8, rtol=0)
    return pred


def evaluate(base, aug, clean, ix):
    diff = base-aug
    draws = diff[ix].mean(1)
    p = min(1.,float(6*(1+(draws >= 2*diff.mean()).sum())/5001))
    halves = [float(diff[g].mean()/base[g].mean()) for g in np.array_split(np.arange(len(base)),2)]
    gain = float(diff.mean()/base.mean())
    ex = float(diff[clean].mean()/base[clean].mean())
    return dict(reduction=gain, halves=halves, excluding2020=ex, adjusted_p=p,
                passes=gain>=.01 and min(*halves,ex)>0 and p<=.05)


def run(check):
    z, market, t, test, clean, *_ = dt.inputs(check)
    previous = json.loads((dt.translation.HERE/"dispersion_transfer_result.json").read_bytes())
    n = len(test)
    ix = ((np.random.default_rng(866).integers(n,size=(5000,(n+7)//8,1))
           +np.arange(8))%n).reshape(5000,-1)[:,:n]
    out = {}
    for key,(own,y) in zip(("sector","style"),z):
        check()
        x = np.column_stack([np.ones(len(t)),own,dt.features(market,t)])
        models = [x,x[:,[0,3,4]],x[:,:3]]
        rows = []
        for i in test:
            end = i-5
            assert end >= 200 and t[end-1]+6 == t[i]
            rows.append([predict(a,y,i,end) for a in models]+[np.quantile(y[:end],.75)])
        full,spy,local,threshold = np.asarray(rows).T
        alert, high = full>threshold, y[test]>threshold
        losses = {k:(v-y[test])**2 for k,v in
                  dict(full=full,spy=spy,own=local,trailing=own[test,1]).items()}
        mse = {k:float(v.mean()) for k,v in losses.items()}
        assert abs(mse["full"]-previous[key]["baseline"]) < 1e-10
        tests = {a+"_vs_"+b:evaluate(losses[b],losses[a],clean,ix)
                 for a,b in (("full","spy"),("full","own"),("own","trailing"))}
        out[key] = dict(n=n,mse=mse,tests=tests,alerts=int(alert.sum()),
                        hits=int((high&alert).sum()),events=int(high.sum()),
                        precision=float(high[alert].mean()) if alert.any() else None,
                        prevalence=float(high.mean()))
    check()
    return out


if __name__ == "__main__":
    report = run(dt.translation.idle_check())
    path = dt.translation.HERE/"dispersion_baseline_result.json"
    if path.exists() and json.loads(path.read_bytes()) != report:
        raise ValueError("replay drift")
    path.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    print(report)
