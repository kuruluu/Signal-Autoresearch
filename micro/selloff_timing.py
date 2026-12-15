"""Within-year shift diagnostic. Statistical resamples never generate orders."""
import json
import numpy as np
import selloff_book as sb


def terminal(indices, limits, buys, sells, income):
    cash, accrued, free, n = 10000., 0., 0, 0
    for i in indices:
        if i < free or buys[i] >= limits[i]:
            continue
        q = int(cash // (limits[i] * 1.0015))
        if q <= 0:
            raise ValueError("insufficient capital")
        cash -= q * buys[i] * 1.0015
        cash += q * sells[i] * .9985
        accrued += q * income[i]
        free = i + 7
        n += 1
    return cash + accrued, n


def strata(years, move):
    raw = sb.ot.src.load()[0]
    history = np.array([r["c"]/r["o"]-1 for r in raw])
    start = len(raw)-6-len(move)
    assert start >= 20
    np.testing.assert_array_equal(np.round(history[start:-6],12), move)
    cells = {}
    for i in np.flatnonzero(abs(move) >= .01):
        t = start+i
        high = np.mean(history[t-20:t]**2) >= .0001
        cells.setdefault((years[i], abs(move[i]) >= .02, high), []).append(i)
    return [np.array(ix) for ix in cells.values() if min(move[ix]) < 0 < max(move[ix])]


def run(check, conditional=False):
    check()
    dates, move, *_ = sb.ot.observations()
    rows = [r for r in sb.ot.src.load()[0] if r["t"][:10] >= dates[0]]
    times = [r["t"][:10] for r in rows]
    assert times[:-6] == dates.tolist()
    o, c = np.array([[r["o"], r["c"]] for r in rows], float).T
    dividends = json.loads(sb.ot.engine.SOURCE.read_bytes())["dividends"]
    div = np.array([dividends.get(t, 0.) for t in times])
    cumulative = div.cumsum()
    args = ((np.floor(c[:-6]*102+1e-9)/100).tolist(), o[1:-5].tolist(),
            o[6:].tolist(), (cumulative[6:]-cumulative[1:-5]).tolist())
    flags = move <= -.01
    years = np.array([t[:4] for t in dates])
    labels = sorted(set(years.tolist()))
    groups = [flags[years == y] for y in labels]
    cells = strata(years, move) if conditional else []
    rng = np.random.default_rng(862 if conditional else 861)
    draws = np.empty((5000, 1+len(labels), 2))
    for k in range(len(draws)):
        if k % 500 == 0:
            check()
        if conditional:
            shifted = flags.copy()
            if k:
                for ix in cells:
                    shifted[ix] = rng.permutation(flags[ix])
        else:
            shifted = np.concatenate([np.roll(g, rng.integers(len(g))) if k else g for g in groups])
        ids = np.flatnonzero(shifted)
        draws[k, 0] = terminal(ids.tolist(), *args)
        for j, y in enumerate(labels, 1):
            draws[k, j] = terminal(ids[years[ids] != y].tolist(), *args)
        if k < 4:
            with sb.ledger.capture(f"selloff-sign-{k}" if conditional else f"selloff-timing-{k}"):
                b = sb.simulate(times, o, c, div, np.r_[shifted, [False]*6], 15, False)
            assert abs(b["ending"]-draws[k,0,0]) < 1e-6 and b["entries"] == draws[k,0,1]
    check()
    result = {}
    for j, key in enumerate(["all"] + ["omit_"+y for y in labels]):
        equity, entries = draws[:,j].T
        growth = (equity/10000)**(252/(len(times)-2))-1
        result[key] = dict(ending=equity[0], cagr=growth[0], trades=int(entries[0]),
                           null_cagr=np.quantile(growth[1:], [.025,.5,.975]).tolist(),
                           null_trades=np.quantile(entries[1:], [.025,.5,.975]).tolist(),
                           upper_tail=float(np.mean(equity >= equity[0])))
    result["passes_diagnostic"] = result["all"]["upper_tail"] <= .05 and all(
        r["cagr"] > r["null_cagr"][1] for r in result.values())
    if conditional:
        del result["passes_diagnostic"]
        result.update(mobile_events=sum(map(len,cells)), mixed_cells=len(cells),
                      passes_sign_check=max(result[key]["upper_tail"] for key in ("all","omit_2020")) <= .05)
    return result


if __name__ == "__main__":
    import sys
    conditional = "--sign" in sys.argv
    report = run(sb.translation.idle_check(), conditional)
    path = sb.HERE / ("selloff_sign_result.json" if conditional else "selloff_timing_result.json")
    if path.exists() and json.loads(path.read_bytes()) != report:
        raise ValueError("replay drift")
    path.write_text(json.dumps(report, indent=2, allow_nan=False)+"\n")
    print(report)
