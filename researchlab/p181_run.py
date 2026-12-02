import json,hashlib,zipfile,io,subprocess,sys
from pathlib import Path
import numpy as np
import pandas as pd
from .p181_avgcor import forecast
from .p176_run import factor
from .reality_check import stationary_indices
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/replication_first/p181_monthly_001'

def main():
    if (OUT/'results.json').exists():raise ValueError('Preserve outcomes')
    subprocess.run([sys.executable,'-m','unittest','tests.test_p181_avgcor','-q'],cwd=ROOT,check=True)
    reg=json.loads((OUT/'registration.json').read_text())
    for p,h in reg['inputs'].items():assert hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h
    z=zipfile.ZipFile(ROOT/'research/replication_first/p180_audit/gwz_up_to2021.zip')
    c=pd.read_csv(io.BytesIO(z.read('avgcor_M.csv')),index_col=0)
    c.index=pd.PeriodIndex(pd.to_datetime(c.index.astype(str),format='%Y%m'),freq='M')
    c.columns=pd.PeriodIndex(pd.to_datetime(c.columns,format='%Y%m'),freq='M')
    y=factor(ROOT/'research/replication_first/p171_audit/aqr_20220307.xlsx','MKT',25).loc['1926-07':'2021-12']
    assert y.index.equals(pd.period_range('1926-07','2021-12',freq='M')) and y.notna().all()
    for t in y.index[240:-1]:assert np.isfinite(c.loc[y.index[:y.index.get_loc(t)+1],t]).all()
    paths=['researchlab/p181_avgcor.py','researchlab/p181_run.py','researchlab/p176_run.py','researchlab/reality_check.py','tests/test_p181_avgcor.py','research/replication_first/p181_monthly_001/registration.json']
    with (OUT/'analysis_freeze.json').open('x') as f:json.dump({'stage':'Synthetic tests and input checks before forecasts','hashes':{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in paths}},f,indent=2)
    s=forecast(c,y);s.to_csv(OUT/'forecast_panel.csv');results={}
    for name,start,end in [('historical','1963-01','2007-12'),('later','2011-01','2021-12')]:
        p=s.loc[start:end];assert p.index.equals(pd.period_range(start,end,freq='M'))
        base=(p.actual-p['mean'])**2;model=(p.actual-p.forecast)**2;loss=(base-model).to_numpy();r2=float(1-model.sum()/base.sum());bounds=[]
        for block in [3,12,24]:
            idx=stationary_indices(len(p),10000,1/block,np.random.default_rng(181100+block));bounds.append({'block_months':block,'mean_loss_improvement_ci95':np.quantile(loss[idx].mean(1),[.025,.975]).tolist()})
        results[name]={'months':len(p),'R2OS':r2,'mean_loss_improvement':float(loss.mean()),'bootstrap':bounds,'gate':bool(r2>0 and all(x['mean_loss_improvement_ci95'][0]>0 for x in bounds))}
    results.update(validated_strategy=False,independent_confirmation=False,leaderboard_admission=False,limits='External monthly500stock predictor and revisedAQRmarket, not nativequarterly100stock; cohort labels not certified actualrelease vintages. No fundedCAGR/risk-tier/orders.')
    with (OUT/'results.json').open('x') as f:json.dump(results,f,indent=2,allow_nan=False)
    print(json.dumps(results,indent=2))

if __name__=='__main__':main()
