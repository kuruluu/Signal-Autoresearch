import csv,hashlib,io,json,subprocess,sys,zipfile
from pathlib import Path
import numpy as np
import pandas as pd
from .p192_revised import section,rebuild
from .p192_threepass import formation
from .reality_check import stationary_indices
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/replication_first/p192_revised_001'


def main():
    if (OUT/'analysis_freeze.json').exists():raise ValueError('Preserve frozen run')
    reg=json.loads((OUT/'registration.json').read_text())
    for n,h in reg['inputs'].items():assert hashlib.sha256((ROOT/n).read_bytes()).hexdigest()==h
    subprocess.run([sys.executable,'-m','unittest','tests.test_p192_revised','tests.test_p192_threepass','-q'],cwd=ROOT,check=True)
    paths=['researchlab/p192_revised.py','researchlab/p192_revised_run.py','researchlab/p192_threepass.py','researchlab/reality_check.py','tests/test_p192_revised.py','tests/test_p192_threepass.py','research/replication_first/p192_revised_001/registration.json']
    with (OUT/'analysis_freeze.json').open('x') as f:json.dump({'stage':'Inputs/tests checked before revised outcomes','hashes':{n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in paths}},f,indent=2)
    with zipfile.ZipFile(ROOT/'research/replication_first/p185_audit/100portfolios_20220331.zip') as z:text=z.read(z.namelist()[0]).decode()
    bm=rebuild(section(text,'Number of Firms in Portfolios'),section(text,'Average Market Cap'),section(text,'Value Weight Average of BE_FYt-1/ME_June t')).loc['1930-01':'2021-12']
    assert bm.index.equals(pd.period_range('1930-01','2021-12',freq='M'))
    bm.to_csv(OUT/'reconstructed_bm.csv')
    with zipfile.ZipFile(ROOT/'research/replication_first/p185_audit/market_20220327.zip') as z:text=z.read(z.namelist()[0]).decode()
    rows=[r for r in csv.reader(io.StringIO(text)) if r and len(r[0].strip())==6 and r[0].strip().isdigit()]
    market=pd.Series([float(r[1])/100+float(r[4])/100 for r in rows],index=pd.PeriodIndex([r[0].strip() for r in rows],freq='M')).loc[bm.index]
    monthly=np.log1p(market).to_numpy();assert np.isfinite(monthly).all();v=bm.to_numpy();dates=bm.index;results={}
    for h in [1,12]:
        labels=np.array([monthly[j:j+h].sum() if j+h<=len(monthly) else np.nan for j in range(len(monthly))]);windows={}
        for name,w in reg['windows'].items():
            first=pd.Period(w['target_first'],freq='M');last=pd.Period(w['last_actual_allowed'],freq='M')-h+1
            if 'target_last_start' in w:last=min(last,pd.Period(w['target_last_start'],freq='M'))
            rows=[]
            for t in pd.period_range(first,last,freq='M'):
                i=dates.get_loc(t-1);a=formation(v,labels,i,h);assert a['last_training_end']==i
                rows.append({'target_start':t,'target_end':str(t+h-1),'actual':labels[i+1],**a})
            panel=pd.DataFrame(rows).set_index('target_start');assert panel.index.equals(pd.period_range(first,last,freq='M'))
            panel.to_csv(OUT/f'{name}_h{h}.csv');base=(panel.actual-panel['mean'])**2;matched=(panel.actual-panel.matched_mean)**2;model=(panel.actual-panel.forecast)**2;loss=(base-model).to_numpy();bounds=[]
            for block in reg['uncertainty']['blocks_by_horizon'][str(h)]:
                ix=stationary_indices(len(panel),20000,1/block,np.random.default_rng(192500+h*1000+block+(100000 if name=='later' else 0)))
                bounds.append({'block_months':block,'loss_improvement_familywise_ci95':np.quantile(loss[ix].mean(1),[.0125,.9875]).tolist()})
            r2=float(1-model.sum()/base.sum());windows[name]={'forecasts':len(panel),'R2OS_native_mean':r2,'R2OS_matched_mean_diagnostic':float(1-model.sum()/matched.sum()),'mean_loss_improvement':float(loss.mean()),'bootstrap':bounds,'gate':bool(r2>0 and all(a['loss_improvement_familywise_ci95'][0]>0 for a in bounds))}
            print('Horizon',h,name,'complete',flush=True)
        results[str(h)]=windows
    results.update(validated_strategy=False,independent_confirmation=False,leaderboard_admission=False,limits=reg['classification'])
    with (OUT/'results.json').open('x') as f:json.dump(results,f,indent=2,allow_nan=False)
    print(json.dumps(results,indent=2))


if __name__=='__main__':main()
