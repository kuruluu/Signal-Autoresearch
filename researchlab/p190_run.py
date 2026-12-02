import csv,hashlib,io,json,subprocess,sys,zipfile
from pathlib import Path
import numpy as np
import pandas as pd
from .p190_sentiment import forecast
from .reality_check import stationary_indices
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/replication_first/p190_forecast_001'


def main():
    if (OUT/'analysis_freeze.json').exists():raise ValueError('Preserve frozen run')
    reg=json.loads((OUT/'registration.json').read_text())
    for n,h in reg['inputs'].items():assert hashlib.sha256((ROOT/n).read_bytes()).hexdigest()==h
    subprocess.run([sys.executable,'-m','unittest','tests.test_p190_sentiment','-q'],cwd=ROOT,check=True)
    paths=['researchlab/p190_sentiment.py','researchlab/p190_run.py','researchlab/reality_check.py','tests/test_p190_sentiment.py','research/replication_first/p190_forecast_001/registration.json']
    with (OUT/'analysis_freeze.json').open('x') as f:json.dump({'stage':'Inputs/tests verified before outcomes','hashes':{n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in paths}},f,indent=2)
    with zipfile.ZipFile(ROOT/'research/replication_first/p180_audit/gwz_up_to2021.zip') as z:c=pd.read_csv(io.BytesIO(z.read('sntm_5_M.csv')),index_col=0)
    c.index=pd.PeriodIndex(c.index.astype(str),freq='M');c.columns=pd.PeriodIndex(c.columns,freq='M')
    with zipfile.ZipFile(ROOT/'research/replication_first/p185_audit/market_20220327.zip') as z:s=z.read(z.namelist()[0]).decode()
    rows=[r for r in csv.reader(io.StringIO(s)) if r and len(r[0].strip())==6 and r[0].strip().isdigit()]
    m=pd.DataFrame([[float(r[1])/100,float(r[4])/100] for r in rows],index=pd.PeriodIndex([r[0].strip() for r in rows],freq='M'),columns=['excess','rf']).loc['1965-07':'2020-12']
    y=np.log1p(m.excess+m.rf)-np.log1p(m.rf);panel=forecast(c,y);panel.to_csv(OUT/'forecast_panel.csv');result={}
    for name,(start,end) in reg['windows'].items():
        p=panel.loc[start:end];assert p.index.equals(pd.period_range(start,end,freq='M'))
        base=(p.actual-p['mean'])**2;model=(p.actual-p.forecast)**2;loss=(base-model).to_numpy();bounds=[]
        for block in [3,12,24]:
            ix=stationary_indices(len(p),20000,1/block,np.random.default_rng(190000+block+(100000 if name=='later' else 0)));bounds.append({'block_months':block,'mean_loss_improvement_ci95':np.quantile(loss[ix].mean(1),[.025,.975]).tolist()})
        r2=float(1-model.sum()/base.sum());result[name]={'months':len(p),'R2OS':r2,'mean_loss_improvement':float(loss.mean()),'bootstrap':bounds,'gate':bool(r2>0 and all(b['mean_loss_improvement_ci95'][0]>0 for b in bounds))}
    result.update(validated_strategy=False,independent_confirmation=False,leaderboard_admission=False,limits=reg['classification'])
    with (OUT/'results.json').open('x') as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()
