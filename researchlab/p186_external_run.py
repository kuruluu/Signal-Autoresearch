import csv,hashlib,io,json,subprocess,sys,zipfile
from pathlib import Path
import numpy as np
import pandas as pd
from .p186_external import forecast
from .reality_check import stationary_indices
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/replication_first/p186_external_001'


def main():
    if (OUT/'analysis_freeze.json').exists():raise ValueError('Preserve frozen run')
    reg=json.loads((OUT/'registration.json').read_text())
    for n,h in reg['inputs'].items():assert hashlib.sha256((ROOT/n).read_bytes()).hexdigest()==h
    subprocess.run([sys.executable,'-m','unittest','tests.test_p186_external','-q'],cwd=ROOT,check=True)
    paths=['researchlab/p186_external.py','researchlab/p186_external_run.py','researchlab/reality_check.py','tests/test_p186_external.py','research/replication_first/p186_external_001/registration.json']
    with (OUT/'analysis_freeze.json').open('x') as f:json.dump({'stage':'Input hashes and synthetic causality tests passed before outcomes','hashes':{n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in paths}},f,indent=2)
    with zipfile.ZipFile(ROOT/'research/replication_first/p180_audit/gwz_up_to2021.zip') as z:c=pd.read_csv(io.BytesIO(z.read('ndrbl_M.csv')),index_col=0)
    c.index=pd.PeriodIndex(c.index.astype(str),freq='M');c.columns=pd.PeriodIndex(c.columns,freq='M')
    with zipfile.ZipFile(ROOT/'research/replication_first/p185_audit/market_20220327.zip') as z:s=z.read(z.namelist()[0]).decode()
    rows=[r for r in csv.reader(io.StringIO(s)) if r and len(r[0].strip())==6 and r[0].strip().isdigit()]
    m=pd.DataFrame([[float(r[1])/100,float(r[4])/100] for r in rows],index=pd.PeriodIndex([r[0].strip() for r in rows],freq='M'),columns=['excess','rf']).loc['1958-02':'2021-12']
    y=np.log1p(m.excess+m.rf)-np.log1p(m.rf);result={}
    for h in reg['horizons']:
        panel=forecast(c,y,h);panel.to_csv(OUT/f'forecast_h{h}.csv');windows={}
        for n,(first,last) in reg['windows'].items():
            start=pd.Period(first,freq='M')-1;end=pd.Period(last,freq='M')-h;p=panel.loc[start:end]
            assert p.index.equals(pd.period_range(start,end,freq='M')) and p[['actual','forecast','mean']].notna().all().all()
            base=(p.actual-p['mean'])**2;model=(p.actual-p.forecast)**2;loss=(base-model).to_numpy();bounds=[]
            for block in [12,24,60]:
                ix=stationary_indices(len(p),20000,1/block,np.random.default_rng(186500+h*1000+block+(100000 if n=='later' else 0)))
                bounds.append({'block_months':block,'loss_improvement_familywise_ci95':np.quantile(loss[ix].mean(1),[.025/3,1-.025/3]).tolist()})
            r2=float(1-model.sum()/base.sum());windows[n]={'forecasts':len(p),'R2OS':r2,'mean_loss_improvement':float(loss.mean()),'bootstrap':bounds,'gate':bool(r2>0 and all(b['loss_improvement_familywise_ci95'][0]>0 for b in bounds))}
        result[str(h)]=windows;print('Completed horizon',h,flush=True)
    result.update(validated_strategy=False,independent_confirmation=False,leaderboard_admission=False,limits=reg['classification'])
    with (OUT/'results.json').open('x') as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()
