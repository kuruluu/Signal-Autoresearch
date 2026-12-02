"""Finish preregistered later Sharpe endpoint after nonidentified later effect.

Preserves frozen runner and historical outputs; no alternative predictor/window.
"""
import hashlib,json,zipfile,csv,io
import numpy as np
import pandas as pd
from .p197_run import ROOT,OUT,source_panel
from .p197_momentum import features,dynamic,sharpe
from .p195_cfv import daily_section
from .reality_check import stationary_indices


def main():
    freeze=json.loads((OUT/'analysis_freeze.json').read_text())
    assert all(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h for p,h in freeze['hashes'].items())
    assert (OUT/'historical_results.json').exists() and not (OUT/'results.json').exists()
    with zipfile.ZipFile(ROOT/'research/replication_first/p195_audit/ff3_daily_20220331.zip') as z:
        d=daily_section(z.read(z.namelist()[0]).decode(),columns=['Mkt-RF','SMB','HML','RF'])
    with zipfile.ZipFile(ROOT/'research/replication_first/p185_audit/market_20220327.zip') as z:
        rows=[r for r in csv.reader(io.StringIO(z.read(z.namelist()[0]).decode())) if r and len(r[0].strip())==6 and r[0].strip().isdigit()]
    mm=pd.Series([(float(r[1])+float(r[4]))/100 for r in rows],index=pd.PeriodIndex([r[0].strip() for r in rows],freq='M'))
    path=ROOT/'research/replication_first/p197_audit/DM_data_2017_03.tar.gz'
    m=source_panel(path,'m_m_pt_tot.txt');m.index=m.index.to_period('M')
    dd=source_panel(path,'d_m_pt_tot.txt');f=features(m[10]-m[1],dd[10]-dd[1],mm,d['Mkt-RF']+d.RF)
    e=f.loc['2014-01':'2016-12'];assert (e.x==0).all()
    # This is a computational repair, not a changed hypothesis. Freeze it before later strategy statistics.
    files=['researchlab/p197_finish.py']
    with (OUT/'completion.json').open('x') as h:
        json.dump({'reason':'Frozen runner completed historical window then aborted at later slope: all36 later panic predictors zero. Effect unidentified; do not substitute window or drop bootstrap draws. Finish unchanged separately registered strategy endpoint.','hashes':{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in files}},h,indent=2)
    s=dynamic(f).loc['2014-01':'2016-12'];scores=sharpe(s[['static','cvol','inversevar','dynamic']].to_numpy());bounds=[]
    for block in [6,12,24]:
        rng=np.random.default_rng(197001+block+100000)
        stationary_indices(len(e),20000,1/block,rng)  # preserve registered RNG sequence
        ix=stationary_indices(len(s),20000,1/block,rng)
        a=s[['cvol','dynamic']].to_numpy()[ix];sr=a.mean(1)/a.std(1,ddof=1)*np.sqrt(12)
        bounds.append({'block_months':block,'dynamic_minus_cvol_sharpe_ci97_5':np.quantile(sr[:,1]-sr[:,0],[.0125,.9875]).tolist()})
    later={'months':len(s),'effect_slope':None,'effect_status':'Unidentified: all36 lagged bear-times-variance predictors zero','effect_gate':False,'strategy_order':['static','cvol','inversevar','dynamic'],'annualized_sharpes':scores.tolist(),'dynamic_minus_cvol_sharpe':float(scores[3]-scores[1]),'monthly_mean_unnormalized_profit':s[['static','cvol','inversevar','dynamic']].mean().tolist(),'weight_min':s.filter(like='w_').min().to_dict(),'weight_max':s.filter(like='w_').max().to_dict(),'bootstrap':bounds,'sharpe_gate':bool(scores[3]>scores[1] and all(b['dynamic_minus_cvol_sharpe_ci97_5'][0]>0 for b in bounds))}
    result={'historical':json.loads((OUT/'historical_results.json').read_text()),'later':later,'validated_strategy':False,'leaderboard_admission':False,'orders_placed':False}
    with (OUT/'results.json').open('x') as h:json.dump(result,h,indent=2,allow_nan=False)
    print(json.dumps(later,indent=2))


if __name__=='__main__':main()
