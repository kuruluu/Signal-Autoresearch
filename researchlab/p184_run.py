import json,hashlib,zipfile,io,subprocess,sys
from pathlib import Path
import pandas as pd
import numpy as np
from .p184_ogap import forecast
from .p176_run import factor
from .reality_check import stationary_indices
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/replication_first/p184_delayed_001'

def main():
    if (OUT/'results.json').exists():raise ValueError('Preserve outcomes')
    subprocess.run([sys.executable,'-m','unittest','tests.test_p184_ogap','-q'],cwd=ROOT,check=True)
    reg=json.loads((OUT/'registration.json').read_text())
    for p,h in reg['inputs'].items():assert hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h
    z=zipfile.ZipFile(ROOT/'research/replication_first/p180_audit/gwz_up_to2021.zip');c=pd.read_csv(io.BytesIO(z.read('ogap_M.csv')),index_col=0)
    c.index=pd.PeriodIndex(pd.to_datetime(c.index.astype(str),format='%Y%m'),freq='M');c.columns=pd.PeriodIndex(pd.to_datetime(c.columns,format='%Y%m'),freq='M')
    y=factor(ROOT/'research/replication_first/p171_audit/aqr_20220307.xlsx','MKT',25).loc['1945-01':'2021-12'];assert y.index.equals(pd.period_range('1945-01','2021-12',freq='M')) and y.notna().all()
    for i in range(240,len(y)-1):assert np.isfinite(c.loc[y.index[:i+1]-6,y.index[i]-6]).all()
    paths=['researchlab/p184_ogap.py','researchlab/p184_run.py','researchlab/p176_run.py','researchlab/reality_check.py','tests/test_p184_ogap.py','research/replication_first/p184_delayed_001/registration.json']
    with (OUT/'analysis_freeze.json').open('x') as f:json.dump({'stage':'Lag/cohort/warmup tests and input checks before forecasts','hashes':{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in paths}},f,indent=2)
    s=forecast(c,y);s.to_csv(OUT/'forecast_panel.csv');results={}
    for name,start,end in [('historical','1966-01','2005-12'),('primary_later','2010-01','2021-12')]:
        p=s.loc[start:end];assert p.index.equals(pd.period_range(start,end,freq='M'))
        base=(p.actual-p['mean'])**2;model=(p.actual-p.forecast)**2;loss=(base-model).to_numpy();r2=float(1-model.sum()/base.sum());bounds=[]
        for block in [3,12,24]:
            ix=stationary_indices(len(p),10000,1/block,np.random.default_rng(184100+block));bounds.append({'block_months':block,'mean_loss_improvement_ci95':np.quantile(loss[ix].mean(1),[.025,.975]).tolist()})
        results[name]={'months':len(p),'R2OS':r2,'mean_loss_improvement':float(loss.mean()),'bootstrap':bounds,'gate':bool(r2>0 and all(b['mean_loss_improvement_ci95'][0]>0 for b in bounds))}
    results.update(validated_strategy=False,leaderboard_admission=False,independent_confirmation=False,limits='6monthdelayedexternalreconstructedcohorts,notnative1monthlagorcertifiedreleasevintages;revisedAQRmarketproxy.No fundedCAGR/DDtiers/orders.')
    with (OUT/'results.json').open('x') as f:json.dump(results,f,indent=2,allow_nan=False)
    print(json.dumps(results,indent=2))

if __name__=='__main__':main()
