import hashlib,io,json,subprocess,sys,zipfile
from pathlib import Path
import numpy as np
import pandas as pd
from .p198_forecast import prepare,forecasts
from .reality_check import stationary_indices

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/replication_first/p198_forecast_001'


def main():
    if (OUT/'analysis_freeze.json').exists():raise ValueError('Preserve frozen run')
    reg=json.loads((OUT/'registration.json').read_text())
    for p,h in reg['inputs'].items():assert hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h
    subprocess.run([sys.executable,'-m','unittest','tests.test_p198_forecast','-q'],cwd=ROOT,check=True)
    paths=['researchlab/p198_forecast.py','researchlab/p198_forecast_run.py','researchlab/p198_industry.py','researchlab/reality_check.py','tests/test_p198_forecast.py','research/replication_first/p198_forecast_001/registration.json']+list(reg['inputs'])
    with (OUT/'analysis_freeze.json').open('x') as f:json.dump({'stage':'KnownOLS, feature timing and future invariance tests passed before empirical forecasts','hashes':{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in paths}},f,indent=2)
    with zipfile.ZipFile(ROOT/next(iter(reg['inputs']))) as z:f=pd.read_excel(io.BytesIO(z.read('Data/us_data_1946_2013_goyal_french_wrds.xls')),sheet_name=0)
    predictions=forecasts(*prepare(f));results={}
    for name,(first,last) in reg['windows'].items():
        s=predictions.loc[first:last];errors=(s.ensemble-s.actual).to_numpy()**2
        baselines=np.column_stack([(s[b]-s.actual).to_numpy()**2 for b in ['controls','mean']]);loss=baselines-errors[:,None];bounds=[]
        for block in [3,12,24]:
            ix=stationary_indices(len(s),20000,1/block,np.random.default_rng(198101+block+(100000 if name=='later' else 0)))
            bounds.append({'block_months':block,'loss_improvement_ci97_5':np.quantile(loss[ix].mean(1),[.0125,.9875],axis=0).T.tolist()})
        r2=1-errors.sum()/baselines.sum(0)
        results[name]={'months':len(s),'baselines':['controls','mean'],'R2OS':r2.tolist(),'mean_squared_loss_improvement':loss.mean(0).tolist(),'bootstrap':bounds,'gate':bool((r2>0).all() and all(np.array(b['loss_improvement_ci97_5'])[:,0].min()>0 for b in bounds))}
    results.update(validated_strategy=False,leaderboard_admission=False,orders_placed=False)
    with (OUT/'results.json').open('x') as f:json.dump(results,f,indent=2,allow_nan=False)
    print(json.dumps(results,indent=2))


if __name__=='__main__':main()
