"""One preregistered SPY rest-of-day momentum transfer."""
from pathlib import Path
import json,hashlib,datetime
import numpy as np
import pandas as pd
from .p128_sessions import OUT,RAW
from .p40_effect import slope
from .reality_check import stationary_indices
R=Path(__file__).resolve().parents[1]

def predict(x,y,minimum=500):
    out=np.full((len(x),2),np.nan)
    for i in range(minimum,len(x)):
        b=slope(x[:i],y[:i]);a=y[:i].mean()-b*x[:i].mean()
        out[i]=[a+b*x[i],y[:i].mean()]
    return out

def register():
    OUT.mkdir(exist_ok=True)
    paths=[Path(__file__),R/'researchlab/p128_sessions.py',R/'researchlab/p40_effect.py',R/'researchlab/reality_check.py',RAW/'input_manifest.json',RAW/'calendar.json']
    s={'id':'P128_spy_001','utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
       'paper':'Baltussenetal2021 JFE142(1),published October;onlineMay4. Native futures sample endsMay2020. Contemporary singleETF adaptation, not native replication or independent confirmation.',
       'features':'Adjusted15:29minuteclose/previousregularsessionlastminuteclose-1; target15:59minuteclose/15:30minuteopen-1. Available predictor precedes entry; no shared endpoint. Closingauction excluded. No exact futures boundary or executable-fill claim.',
       'input':'Existing frozen SIP2016-2023. Full09:30-16:00sessions only,390unique minutes and positive finiteprices; no filling. Nonstandard session may supply priorclose. Require95percent full-session coverage globally and postissue.',
       'estimation':'OLS intercept plus ROD; minimum500prior eligible observations, expanding daily, no future labels. Score only2021November-2023December. Earlier forecasts diagnostics only, no timing search. Dates already used development history.',
       'gate':'Positive postissue slope with all95percent bootstrap lowerbounds>0 at5/20/60session stationary blocks,5000paths seeds128000+block. Also raw MSEgain>0 versus expanding historical mean and all paired squared-loss advantage bootstrap lowerbounds>0 atsameblocks/seeds. Preliminary gates only; no ClarkWest adjusted significance substituted for raw payoff.',
       'limits':'P40firsthalfhour failure preserved; related hypothesis/data create dependence. No alternative window/ETF/gamma filter/short-horizon rule after failure. Economic/account/borrow/spread/latency and project-wide confirmation still required if passes. No orders or sealed2024-2025.',
       'hashes':{str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}}
    with (OUT/'registration.json').open('x') as f:json.dump(s,f,indent=2)

def freeze():
    s=json.loads((OUT/'registration.json').read_text())
    for p,h in s['hashes'].items():
        if hashlib.sha256((R/p).read_bytes()).hexdigest()!=h:raise ValueError('Changed registered input')
    with (OUT/'analysis_freeze.json').open('x') as f:json.dump({'hashes':{str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [OUT/'registration.json',OUT/'features.csv',OUT/'session_audit.csv',OUT/'quality_summary.json']}},f,indent=2)

def main():
    for s in [json.loads((OUT/'registration.json').read_text()),json.loads((OUT/'analysis_freeze.json').read_text())]:
        for p,h in s['hashes'].items():
            if hashlib.sha256((R/p).read_bytes()).hexdigest()!=h:raise ValueError('Changed frozen input')
    quality=json.loads((OUT/'quality_summary.json').read_text());audit=pd.read_csv(OUT/'session_audit.csv');post=audit[(audit.date>='2021-11-01')&audit.full_session]
    post_coverage=float((post.status=='eligible').mean())
    if not quality['quality_gate'] or post_coverage<.95:raise ValueError('Quality gate failed')
    f=pd.read_csv(OUT/'features.csv');x=f.rest_of_day_return.to_numpy();y=f.last_half_return.to_numpy();assert np.isfinite(x).all() and np.isfinite(y).all()
    predictions=predict(x,y);mask=f.date.to_numpy()>='2021-11-01';xx=x[mask];yy=y[mask];p=predictions[mask];assert np.isfinite(p).all()
    observed=float(slope(xx,yy));loss=(yy-p[:,1])**2-(yy-p[:,0])**2;ci=[]
    for block in (5,20,60):
        idx=stationary_indices(len(yy),5000,1/block,np.random.default_rng(128000+block))
        ci.append({'block':block,'paths':5000,'seed':128000+block,'slope_ci95':np.quantile(slope(xx[idx],yy[idx]),[.025,.975]).tolist(),'paired_raw_loss_advantage_ci95':np.quantile(loss[idx].mean(1),[.025,.975]).tolist()})
    model=float(np.mean((yy-p[:,0])**2));base=float(np.mean((yy-p[:,1])**2));gain=1-model/base
    r={'eligible_full_sample':len(f),'postissue_n':len(yy),'postissue_coverage':post_coverage,'slope':observed,'model_mse':model,'historical_mean_mse':base,'mse_gain':gain,'bootstrap':ci,'advance':bool(observed>0 and gain>0 and all(c['slope_ci95'][0]>0 and c['paired_raw_loss_advantage_ci95'][0]>0 for c in ci)),'strategy_validated':False,'independent_confirmation':False}
    with (OUT/'results.json').open('x') as f:json.dump(r,f,indent=2)
    print(json.dumps(r,indent=2))

if __name__=='__main__':
    import sys
    register() if '--register' in sys.argv else freeze() if '--freeze' in sys.argv else main()
