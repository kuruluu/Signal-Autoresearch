import json,hashlib,zipfile,io,subprocess,sys
from pathlib import Path
import pandas as pd
import numpy as np
from .p180_sop import forecasts
from .reality_check import stationary_indices
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/replication_first/p180_historical_001'

def main():
    if (OUT/'results.json').exists():raise ValueError('Preserve outcomes')
    subprocess.run([sys.executable,'-m','unittest','tests.test_p180_sop','-q'],cwd=ROOT,check=True)
    reg=json.loads((OUT/'registration.json').read_text());p=ROOT/reg['input']['path']
    assert hashlib.sha256(p.read_bytes()).hexdigest()==reg['input']['sha256']
    z=zipfile.ZipFile(p);d=pd.read_excel(io.BytesIO(z.read(reg['input']['member'])),sheet_name='Monthly',usecols=[0,1,2,3])
    d.columns=['date','P','D','E'];d.index=pd.PeriodIndex(pd.to_datetime(d.date.astype(str),format='%Y%m'),freq='M');d=d[['P','D','E']].loc['1927-12':'2007-12']
    assert d.index.equals(pd.period_range('1927-12','2007-12',freq='M'))
    paths=['researchlab/p180_sop.py','researchlab/p180_run.py','researchlab/reality_check.py','tests/test_p180_sop.py','research/replication_first/p180_historical_001/registration.json']
    with (OUT/'analysis_freeze.json').open('x') as f:json.dump({'stage':'Tests and input hashes/calendar passed before outcomes','hashes':{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in paths}},f,indent=2)
    s=forecasts(d);assert s.index.equals(pd.period_range('1948-01','2007-12',freq='M'))
    s.to_csv(OUT/'forecast_panel.csv')
    base=(s.actual-s['mean'])**2;model=(s.actual-s.SOP)**2;loss=(base-model).to_numpy();r2=float(1-model.sum()/base.sum());bounds=[]
    for block in [3,12,24]:
        ix=stationary_indices(len(s),10000,1/block,np.random.default_rng(180100+block));ci=np.quantile(loss[ix].mean(1),[.025,.975]);bounds.append({'block_months':block,'mean_loss_improvement_ci95':ci.tolist()})
    result={'months':len(s),'R2OS':r2,'published_reference_R2OS':.0132,'difference_from_reference':r2-.0132,'mean_loss_improvement':float(loss.mean()),'bootstrap':bounds,'gate':bool(r2>0 and all(x['mean_loss_improvement_ci95'][0]>0 for x in bounds)),'validated_strategy':False,'independent_confirmation':False,'leaderboard_admission':False,'limits':'Constructed monthly dividend return and revised2013levels; no exact native-vintage/target or real-time earnings claim. No later validation, funded CAGR or orders.'}
    with (OUT/'results.json').open('x') as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps(result,indent=2))

if __name__=='__main__':main()
