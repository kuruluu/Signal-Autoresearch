"""Exploratory SPY open-to-open forecasts. No broker or order interface."""
import hashlib
import json
from pathlib import Path
import ledger
import numpy as np

SOURCE = Path("research/replication_first/baltic_dry_equity_audit/bdi_raw_inputs.json")
DIGEST = "2bd0d92f26764ed8dfb206f00d9dcbf40a4b0a76b4985fb839b2363d1f2221b6"
RULES = {
    "momentum": "sum of last 20 open returns",
    "reversal": "negative last open return",
    "risk": "negative 20-session return volatility",
    "closure": "negative last return at Thursday open for Friday-to-next-open exposure (weekday proxy)",
    "trend": "sum of last 60 open returns",
    "shock": "last return divided by trailing 20-session volatility",
    "drawdown": "distance below 60-session cumulative peak",
    "downside": "20-session downside RMS",
}
PROTOCOL = dict(version=1, target="SPY total return from next open to following open",
    history="2016-2023 reused, exploratory", inputs="prior opening prints and dividend entitlements",
    baseline="expanding mean", purge=2, warmup=504, refit=63,
    model="fixed ridge penalty 10; training-only scaling; no tuning",
    primary="paired mean squared error reduction vs mean, positive in both halves",
    uncertainty="2000 circular 20-session block draws; family of 36; single-study 95% descriptive",
    economics="long if positive else idle; 5bp per exposure change; zero idle yield; open proxy only",
    limitations="No executable quotes, delayed dividend payments, financing or intraday marks. No promotion.")

def data():
    raw = SOURCE.read_bytes()
    if hashlib.sha256(raw).hexdigest() != DIGEST:
        raise ValueError("Source digest")
    d = json.loads(raw)
    days = sorted(d["opens"])
    assert len(days) == 2012 and days[-1] <= "2023-12-31"
    price = np.array([d["opens"][day] for day in days])
    div = np.array([d["dividends"].get(day, 0) for day in days])
    assert (price > 0).all() and np.count_nonzero(div) == 32
    r = (price[1:] + div[1:]) / price[:-1] - 1
    # Row i ends at open i+60. Enter at i+61. Omit unscheduled closures
    # as predictors by using only the weekday known on the decision date.
    w = np.lib.stride_tricks.sliding_window_view(r, 60)[:-2]
    recent = w[:, -20:]
    vol = recent.std(1)
    from datetime import date
    friday = np.array([date.fromisoformat(day).weekday() == 4 for day in days[61:-1]])
    path = np.log1p(w).cumsum(1)
    return dict(zip(RULES, [recent.sum(1), -w[:, -1], -vol, -w[:, -1]*friday,
        w.sum(1), w[:, -1]/vol, path[:, -1]-path.max(1),
        np.sqrt(np.mean(np.minimum(recent, 0)**2, axis=1))])), r[61:]

def forecast(x, y):
    predictions, means = [], []
    for i in range(504, len(y), 63):
        train = x[:i-2]
        target = y[:i-2]
        z = (x[:i+63]-train.mean(0))/np.maximum(train.std(0), 1e-10)
        fit = z[:i-2]
        beta = np.linalg.solve(fit.T@fit + 10*np.eye(x.shape[1]), fit.T@(target-target.mean()))
        pred = target.mean()+z[i:i+63]@beta
        predictions.extend(pred)
        means.extend([target.mean()]*len(pred))
    return np.array(predictions), np.array(means)

def account(y, position, name='proxy'):
    changes = np.abs(np.diff(np.r_[0., position]))
    factors = (1+position*y)*(1-0.0005*changes)
    factors[-1] *= 1-0.0005*position[-1]
    curve = 10000*np.r_[1., factors.cumprod()]
    if ledger.active.get() is not None:
        days=sorted(json.loads(SOURCE.read_bytes())['opens'])[565:]
        if len(days)!=len(y)+1: raise ValueError('alignment')
        ledger.exposure(name,days,position,y,curve)
    return dict(end=float(curve[-1]), cagr=float((curve[-1]/10000)**(252/len(y))-1),
                drawdown=float(1-min(curve/np.maximum.accumulate(curve))))

def score(names):
    features, y = data()
    x = np.column_stack([features[n] for n in names])
    p, b = forecast(x, y)
    actual = y[504:]
    base = (actual-b)**2
    gain = base-(actual-p)**2
    rng = np.random.default_rng(702)
    n = len(gain)
    start = rng.integers(n, size=(2000, (n+19)//20))
    idx = ((start[:,:,None]+np.arange(20))%n).reshape(2000,-1)[:,:n]
    draws = gain[idx].mean(1)/base.mean()
    exposure = (p>0).astype(float)
    result = dict(n=n, blocks=n//20, improvement=float(gain.mean()/base.mean()),
        interval=np.quantile(draws,[.025,.975]).tolist(),
        halves=[float(g.sum()/v.sum()) for g,v in zip(np.array_split(gain,2),np.array_split(base,2))],
        strategy=account(actual, exposure,'strategy'), held=account(actual,np.ones(n),'held'),
        matched=account(actual,np.full(n,exposure.mean()),'matched'))
    if len(names)==2:
        result["correlation"] = float(np.corrcoef(x[504:].T)[0,1])
        result["gain_over_each"] = {}
        for name in names:
            single,_ = forecast(features[name][:,None],y)
            result["gain_over_each"][name] = float((((single-actual)**2).mean()-((p-actual)**2).mean())/base.mean())
    assert np.isclose(result["improvement"],1-sum((a-f)**2 for a,f in zip(actual,p))/sum(base))
    return result

def verify():
    rng = np.random.default_rng(41)
    x = rng.normal(size=(1600,1))
    noise = rng.normal(size=len(x))
    for effect in (0,1):
        y = effect*x[:,0]+noise
        p,b = forecast(x,y)
        gain = 1-np.mean((p-y[504:])**2)/np.mean((b-y[504:])**2)
        assert abs(gain-effect*.5)<.1
        y[502:] += 3
        assert np.allclose(forecast(x,y)[0][:63],p[:63])
    assert np.isclose(account(np.zeros(10),np.ones(10))["end"],10000*.9995**2)
    data()
