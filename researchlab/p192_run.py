import hashlib,io,json,subprocess,sys,zipfile
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.io import loadmat
from .p192_threepass import formation
from .reality_check import stationary_indices
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/replication_first/p192_native_001'


def main():
    if (OUT/'analysis_freeze.json').exists():raise ValueError('Preserve frozen run; inspect before restarting')
    reg=json.loads((OUT/'registration.json').read_text())
    for n,h in reg['inputs'].items():assert hashlib.sha256((ROOT/n).read_bytes()).hexdigest()==h
    subprocess.run([sys.executable,'-m','unittest','tests.test_p192_threepass','-q'],cwd=ROOT,check=True)
    paths=['researchlab/p192_threepass.py','researchlab/p192_run.py','researchlab/reality_check.py','tests/test_p192_threepass.py','research/replication_first/p192_native_001/registration.json']
    with (OUT/'analysis_freeze.json').open('x') as f:json.dump({'stage':'Synthetic reference/timing tests and sources verified before outcomes','hashes':{n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in paths}},f,indent=2)
    with zipfile.ZipFile(ROOT/'research/replication_first/p192_audit/PublicData_Original.zip') as z:
        b=loadmat(io.BytesIO(z.read('Public/100-size-BM ptfs 1927-2010 Ken French Data.mat')))
        r=loadmat(io.BytesIO(z.read('Public/mkt_ret_monthly.mat')))
    idx=pd.PeriodIndex(b['yrmolist'].ravel().astype(int).astype(str),freq='M')
    ridx=pd.PeriodIndex(r['ffdates'].ravel().astype(int).astype(str),freq='M')
    assert idx.equals(pd.period_range('1927-01','2010-12',freq='M'))
    assert ridx.equals(pd.period_range('1926-07','2011-12',freq='M'))
    selected=(idx>=pd.Period('1930-01',freq='M'))&(idx<=pd.Period('2010-12',freq='M'))
    v=b['bm'][selected];dates=idx[selected];monthly=r['log_mktret'].ravel();result={}
    for h in [1,12]:
        raw=np.array([monthly[j:j+h].sum() if j+h<=len(monthly) else np.nan for j in range(len(monthly))])
        labels=pd.Series(raw,index=ridx).loc[dates].to_numpy();assert np.isfinite(labels).all()
        rows=[]
        for i in range(len(dates)-1):
            if dates[i]+1<pd.Period('1980-01',freq='M'):continue
            a=formation(v,labels,i,h)
            assert a['last_training_end']==i
            rows.append({'target_start':dates[i]+1,'formation':str(dates[i]),'target_end':str(dates[i]+h),'actual':labels[i+1],**a})
        panel=pd.DataFrame(rows).set_index('target_start');assert panel.index.equals(pd.period_range('1980-01','2010-12',freq='M'))
        panel.to_csv(OUT/f'forecasts_h{h}.csv')
        base=(panel.actual-panel['mean'])**2;matched=(panel.actual-panel.matched_mean)**2;model=(panel.actual-panel.forecast)**2
        loss=(base-model).to_numpy();bounds=[]
        for block in reg['uncertainty']['blocks_by_horizon'][str(h)]:
            ix=stationary_indices(len(panel),20000,1/block,np.random.default_rng(192000+h*1000+block))
            bounds.append({'block_months':block,'loss_improvement_familywise_ci95':np.quantile(loss[ix].mean(1),[.0125,.9875]).tolist()})
        r2=float(1-model.sum()/base.sum());result[str(h)]={'forecasts':len(panel),'R2OS_native_mean':r2,'R2OS_matched_mean_diagnostic':float(1-model.sum()/matched.sum()),'mean_loss_improvement':float(loss.mean()),'last_actual_month':str(panel.iloc[-1].target_end),'bootstrap':bounds,'gate':bool(r2>0 and all(a['loss_improvement_familywise_ci95'][0]>0 for a in bounds))}
        print('Horizon',h,'completed',flush=True)
    result.update(validated_strategy=False,independent_confirmation=False,leaderboard_admission=False,limits=reg['classification'])
    with (OUT/'results.json').open('x') as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()
