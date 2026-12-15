"""Synchronized panel contrasts for the SPY reversal hypothesis."""
import json
import numpy as np
import direction_transfer as dt
import overnight_transfer as ot
import panel
import translation


def contrast(mask, y):
    n = mask.sum(1)
    eligible = (n > 0) & (n < mask.shape[1])
    selected = (mask*y).sum(1)/np.maximum(n, 1)
    peers = (~mask*y).sum(1)/np.maximum(mask.shape[1]-n, 1)
    return eligible, selected, selected-peers


def run(check):
    check()
    mask = np.array([[0, 0], [1, 0], [1, 1], [0, 1]], bool)
    common = np.repeat(np.arange(4.)[:, None], 2, axis=1)
    use, _, diff = contrast(mask, common)
    assert use.tolist() == [False, True, False, True]
    np.testing.assert_allclose(diff[use], 0)
    np.testing.assert_allclose(contrast(mask, common+.004*mask)[2][use], .004)
    dates, _, spy, *_ = ot.observations()
    n = len(dates)
    out, series, weights = {}, [], []
    for name, data in (("sector", panel.panel()), ("style", dt.cohort()[0])):
        check()
        p, days, o, c, _, _, div, _ = data
        assert not panel.audit(data)["exclusions"]
        t = np.arange(days.index(dates[0]), len(days)-6)
        assert np.array_equal(np.array(days)[t], dates)
        selected = np.round(c[t]/o[t]-1, 12) <= -.01
        y = panel.labels(o, div, t, 5)
        assert np.isfinite(y).all()
        eligible, a, diff = contrast(selected, y)
        clean = np.array([not any(d.startswith("2020") for d in days[i:i+7]) for i in t])
        for suffix, valid in (("all", eligible), ("exclude2020", eligible & clean)):
            parts = np.array_split(np.arange(n), 2)
            halves = [float(diff[ix][valid[ix]].mean()) for ix in parts]
            out[name+"_"+suffix] = dict(symbols=list(p.SYMBOLS), dates=int(valid.sum()),
                selected=float(a[valid].mean()), excess_spy=float((a-spy[:,3])[valid].mean()),
                spread=float(diff[valid].mean()), halves=halves, win=float((diff[valid]>0).mean()))
            series.append(diff*valid)
            weights.append(valid.astype(float))
    num, den = np.stack(series, 1), np.stack(weights, 1)
    rng = np.random.default_rng(863)
    draws = []
    for k in range(50):
        if k % 10 == 0:
            check()
        ix = ((rng.integers(n, size=(100,(n+19)//20,1))+np.arange(20))%n).reshape(100,-1)[:,:n]
        draws.append(num[ix].sum(1)/den[ix].sum(1))
    for r, sample in zip(out.values(), np.vstack(draws).T):
        r["interval"] = np.quantile(sample, [.025,.975]).tolist()
        r["adjusted_p"] = min(1., float(4*(1+(sample >= 2*r["spread"]).sum())/5001))
        r["passes"] = r["dates"] >= 100 and min(r["halves"]) > 0 and r["adjusted_p"] <= .05
    check()
    return out


if __name__ == "__main__":
    result = run(translation.idle_check())
    dest = translation.HERE/"selloff_peers_result.json"
    if dest.exists() and result != json.loads(dest.read_bytes()):
        raise ValueError("replay drift")
    dest.write_text(json.dumps(result, indent=2, allow_nan=False)+"\n")
    print(result)
