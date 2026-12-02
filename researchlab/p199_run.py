import hashlib,io,json,subprocess,sys,zipfile
from pathlib import Path
import numpy as np
import pandas as pd
from .p199_forecast import prepare,forecast_one
from .reality_check import stationary_indices

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/replication_first/p199_ep_001'


def main():
    if (OUT/'analysis_freeze.json').exists():raise ValueError('Preserve frozen run')
    reg=json.loads((OUT/'registration.json').read_text())
    for p,h in reg['inputs'].items():assert hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h
    subprocess.run([sys.executable,'-m','unittest','tests.test_p199_posterior','-q'],cwd=ROOT,check=True)
    paths=['researchlab/p199_posterior.py','researchlab/p199_forecast.py','researchlab/p199_run.py','researchlab/reality_check.py','tests/test_p199_posterior.py','research/replication_first/p199_ep_001/registration.json']+list(reg['inputs'])
    with (OUT/'analysis_freeze.json').open('x') as h:json.dump({'stage':'Independent posterior and chronology tests passed before empirical posterior fits','hashes':{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in paths}},h,indent=2)
    with zipfile.ZipFile(ROOT/'research/replication_first/p140_audit/native_package.zip') as z:
        name=next(n for n in z.namelist() if n.endswith('Returns_econ_tech_data.xls'))
        frame=prepare(pd.read_excel(io.BytesIO(z.read(name)),sheet_name='Monthly'))
    rows=[]
    # Local row-level forecasts are not included in repository checkpoint allowlist.
    with (OUT/'local_forecasts.jsonl').open('x') as cache:
        for i in range(240,len(frame)):
            try:r=forecast_one(frame,i)
            except ValueError as e:
                with (OUT/'completion.json').open('x') as h:json.dump({'status':'numerical_gate_failed_no_performance_inference','month':str(frame.index[i]),'completed_forecasts':len(rows),'reason':str(e),'no_rescue':True},h,indent=2)
                print('Numerical stop:',frame.index[i],str(e),flush=True);return
            cache.write(json.dumps(r)+'\n');cache.flush();rows.append(r)
            if len(rows)%120==0:print('Completed',len(rows),'forecasts through',r['month'],flush=True)
    f=pd.DataFrame(rows);loss=np.c_[(f.unconstrained-f.actual)**2,(f['mean']-f.actual)**2]-(f.EP-f.actual).to_numpy()[:,None]**2
    errors=(f.EP-f.actual).to_numpy()**2;base=np.c_[(f.unconstrained-f.actual)**2,(f['mean']-f.actual)**2];bounds=[]
    for block in [3,12,24]:
        ix=stationary_indices(len(f),20000,1/block,np.random.default_rng(199101+block))
        bounds.append({'block_months':block,'loss_improvement_ci97_5':np.quantile(loss[ix].mean(1),[.0125,.9875],axis=0).T.tolist()})
    r2=1-errors.sum()/base.sum(0)
    result={'months':len(f),'baselines':['unconstrained_Bayes','matched_historical_mean'],'R2OS':r2.tolist(),'mean_loss_improvement':loss.mean(0).tolist(),'bootstrap':bounds,'minimum_ESS':np.min(np.array(f.ESS.tolist()),axis=0).tolist(),'maximum_MCSE':np.max(np.array(f.MCSE.tolist()),axis=0).tolist(),'historical_gate':bool((r2>0).all() and all(np.array(b['loss_improvement_ci97_5'])[:,0].min()>0 for b in bounds)),'independent_confirmation':False,'validated_strategy':False,'leaderboard_admission':False,'orders_placed':False}
    with (OUT/'results.json').open('x') as h:json.dump(result,h,indent=2,allow_nan=False)
    print(json.dumps(result,indent=2),flush=True)


if __name__=='__main__':main()
