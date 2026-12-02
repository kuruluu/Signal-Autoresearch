import json,hashlib,zipfile,io,subprocess,sys
from pathlib import Path
import numpy as np
import pandas as pd
from .p181_avgcor import forecast
from .p176_run import factor
from .reality_check import stationary_indices
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/replication_first/p182_forecast_001'

def main():
    if (OUT/'results.json').exists():raise ValueError('Preserve results')
    subprocess.run([sys.executable,'-m','unittest','tests.test_p181_avgcor','-q'],cwd=ROOT,check=True)
    reg=json.loads((OUT/'registration.json').read_text())
    for p,h in reg['inputs'].items():assert hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h
    z=zipfile.ZipFile(ROOT/'research/replication_first/p180_audit/gwz_up_to2021.zip');c=pd.read_csv(io.BytesIO(z.read('skvw_M.csv')),index_col=0)
    c.index=pd.PeriodIndex(pd.to_datetime(c.index.astype(str),format='%Y%m'),freq='M');c.columns=pd.PeriodIndex(pd.to_datetime(c.columns,format='%Y%m'),freq='M')
    y=factor(ROOT/'research/replication_first/p171_audit/aqr_20220307.xlsx','MKT',25).loc['1960-01':'2021-12']
    assert y.index.equals(pd.period_range('1960-01','2021-12',freq='M')) and y.notna().all()
    # First permissible target is one month after the first 240 completed pairs.
    assert str(y.index[241])=='1980-02'
    for i in range(240,len(y)-1):assert np.isfinite(c.loc[y.index[:i+1],y.index[i]]).all()
    paths=['researchlab/p182_forecast_run.py','researchlab/p181_avgcor.py','researchlab/p176_run.py','researchlab/reality_check.py','tests/test_p181_avgcor.py','research/replication_first/p182_forecast_001/registration.json']
    with (OUT/'analysis_freeze.json').open('x') as f:json.dump({'stage':'Timing/cohort tests and input checks passed before outcomes','hashes':{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in paths}},f,indent=2)
    s=forecast(c,y);assert str(s.index[0])=='1980-02';assert s.iloc[0].training_pairs==240;s.to_csv(OUT/'forecast_panel.csv');result={}
    for name,start,end in [('historical','1980-02','2016-12'),('later_original_sample_extension','2017-01','2021-12'),('primary_post_publication','2020-01','2021-12')]:
        p=s.loc[start:end];assert p.index.equals(pd.period_range(start,end,freq='M'))
        base=(p.actual-p['mean'])**2;model=(p.actual-p.forecast)**2;loss=(base-model).to_numpy();r2=float(1-model.sum()/base.sum());bounds=[]
        for block in [3,12,24]:
            idx=stationary_indices(len(p),10000,1/block,np.random.default_rng(182200+block));bounds.append({'block_months':block,'mean_loss_improvement_ci95':np.quantile(loss[idx].mean(1),[.025,.975]).tolist()})
        result[name]={'months':len(p),'R2OS':r2,'mean_loss_improvement':float(loss.mean()),'bootstrap':bounds,'gate':bool(r2>0 and all(b['mean_loss_improvement_ci95'][0]>0 for b in bounds))}
    result.update(validated_strategy=False,leaderboard_admission=False,independent_confirmation=False,limits='External predictor/targetvintages; not native originaleffect replication. Only24postpublicationmonths andoverlapping60monthdiagnostic, no fundedCAGR/DDtiers/orders.')
    with (OUT/'results.json').open('x') as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps(result,indent=2))

if __name__=='__main__':main()
