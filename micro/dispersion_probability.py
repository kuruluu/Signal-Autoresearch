"""Chronological sector tracking-risk probability diagnostics."""
import json
import numpy as np
from dispersion_book import setup, panel, tr


def sigmoid(z):
    return np.exp(-np.logaddexp(0.,-z))


def fit(x,y,row):
    scale = np.maximum(x.std(0),1e-10)
    center = x.mean(0)
    a = np.column_stack([np.ones(len(y)),(x-center)/scale])
    penalty = np.eye(a.shape[1])
    penalty[0,0] = 0
    beta = np.zeros(a.shape[1])
    for _ in range(40):
        p = sigmoid(a@beta)
        gradient = a.T@(p-y)+penalty@beta
        if np.max(abs(gradient)) < 1e-8:
            break
        h = (a.T*(p*(1-p)))@a+penalty
        beta -= np.linalg.solve(h,gradient)
    else:
        raise ValueError("score did not converge")
    return float(sigmoid(np.r_[1.,(row-center)/scale]@beta))


def predict(x,y,i):
    train = slice(i-257,i-5)
    labels = y[train]
    assert len(labels)==252 and train.start>=0 and train.stop-1+6==i
    return [(labels.sum()+1)/254]+[fit(x[train,:k],labels,x[i,:k]) for k in (1,2,3)]


def controls():
    rng = np.random.default_rng(870)
    x = rng.normal(size=(600,3))
    shots = rng.random(600)
    for y,signal in [(shots<.5,False),(shots<sigmoid(2*x[:,2]),True)]:
        p = np.array([predict(x,y,i) for i in range(300,600,3)])
        loss = ((p-y[300::3,None])**2).mean(0)
        assert (loss[-1]<.8*loss[0]) if signal else abs(loss[-1]-loss[0])<.04
    before = predict(x,y,400)
    y[395:] = ~y[395:]
    x[401:] += 99
    np.testing.assert_array_equal(before,predict(x,y,400))


def describe(p,y):
    bins = []
    for j in range(5):
        use = (p*5).astype(int)==j
        if use.any():
            bins.append([j,int(use.sum()),float(p[use].mean()),float(y[use].mean())])
    return dict(brier=float(np.mean((p-y)**2)),mean=float(p.mean()),bins=bins,
                log_loss=float(-np.log(np.where(y,p,1-p)).mean()))


def run(check):
    check()
    controls()
    data,t,_,plans,_,_,_,clean = setup(check)
    _,days,o,_,_,_,cash,spy = data
    r = (o[1:]+np.diff(cash,axis=0))/o[:-1]-1
    op = np.array([spy["opens"][d] for d in days])
    div = np.array([spy["dividends"].get(d,0.) for d in days])
    market = (op[1:]+div[1:])/op[:-1]-1
    origins = np.arange(t[0]-257,t[-1]+1)
    assert origins[0]>=126
    test = t-origins[0]
    scores = np.array([(1+r[i-126:i]).prod(0) for i in origins])
    top = np.array([tr.weights(v,"top3",None) for v in scores])
    np.testing.assert_array_equal(top[test],plans["top"])
    active = top-1/9
    target = (panel.labels(o,cash,origins,5)*active).sum(1)
    old = json.loads((tr.HERE/"dispersion_attribution_result.json").read_bytes())
    assert abs(np.prod(1+(panel.labels(o,cash,t,5)*top[test]).sum(1))*10000-old["ideal"]["top"])<1e-6
    y = abs(target)>=.01
    x = np.log(np.maximum(1e-12,[
        [(market[i-20:i]**2).mean(),((r[i-20:i]@w)**2).mean(),r[i-20:i].var(1).mean()]
        for i,w in zip(origins,active)]))
    pred = []
    for k,i in enumerate(test):
        if k%70==0:
            check()
        pred.append(predict(x,y,i))
    y = y[test]
    keys = ["prevalence","spy","roster","full"]
    models = {k:describe(p,y) for k,p in zip(keys,np.array(pred).T)}
    loss = (np.array(pred)-y[:,None])**2
    n = len(y)
    ix = ((np.random.default_rng(869).integers(n,size=(5000,(n+7)//8,1))
           +np.arange(8))%n).reshape(5000,-1)[:,:n]
    tests = {}
    for a,b in [(1,0),(2,1),(3,2),(3,0)]:
        diff = loss[:,b]-loss[:,a]
        p = min(1.,float(4*(1+(diff[ix].mean(1)>=2*diff.mean()).sum())/5001))
        gains = [float(diff[g].mean()/loss[g,b].mean()) for g in
                 [np.arange(n),*np.array_split(np.arange(n),2),clean]]
        tests[keys[a]+"_vs_"+keys[b]] = dict(gains=gains,p_adjusted=p,
            passes=gains[0]>=.01 and min(gains)>0 and p<=.05)
    check()
    return dict(n=n,events=int(y.sum()),models=models,tests=tests)


if __name__=="__main__":
    report = run(tr.idle_check())
    path = tr.HERE/"dispersion_probability_result.json"
    if path.exists() and json.loads(path.read_bytes()) != report:
        raise ValueError("replay drift")
    path.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    print(report["events"],report["tests"],report["models"]["full"])
