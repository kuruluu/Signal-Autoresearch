import csv,hashlib,io,json,subprocess,sys,zipfile
from pathlib import Path
import numpy as np
import pandas as pd
from .p194_takeover import design,stats,bootstrap_stats
from .reality_check import stationary_indices
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/replication_first/p194_factor_001'


def main():
    if (OUT/'analysis_freeze.json').exists():raise ValueError('Preserve frozen run')
    reg=json.loads((OUT/'registration.json').read_text())
    for n,h in reg['inputs'].items():assert hashlib.sha256((ROOT/n).read_bytes()).hexdigest()==h
    subprocess.run([sys.executable,'-m','unittest','tests.test_p194_takeover','-q'],cwd=ROOT,check=True)
    paths=['researchlab/p194_takeover.py','researchlab/p194_run.py','researchlab/reality_check.py','tests/test_p194_takeover.py','research/replication_first/p194_factor_001/registration.json']
    with (OUT/'analysis_freeze.json').open('x') as f:json.dump({'stage':'Tests and input hashes checked before factor outcomes','hashes':{n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in paths}},f,indent=2)
    tma=pd.read_csv(ROOT/'research/replication_first/p194_audit/tma_monthly_2023.csv',skiprows=4)
    tma.index=pd.PeriodIndex(pd.to_datetime(tma.date),freq='M');y=pd.to_numeric(tma.TMA_roll,errors='raise').loc['1986-07':'2022-12']/100
    with zipfile.ZipFile(ROOT/'research/replication_first/p194_audit/ff3_20230219.zip') as z:text=z.read(z.namelist()[0]).decode()
    rows=[r for r in csv.reader(io.StringIO(text)) if r and len(r[0].strip())==6 and r[0].strip().isdigit()]
    factors=pd.DataFrame([[float(v)/100 for v in r[1:4]] for r in rows],index=pd.PeriodIndex([r[0].strip() for r in rows],freq='M'),columns=['Mkt-RF','SMB','HML'])
    result={}
    for name,(first,last) in reg['windows'].items():
        a=y.loc[first:last];b=factors.loc[first:last];yy,x=design(a,b);mean,alpha=stats(yy,x);bounds=[]
        for block in [3,12,24]:
            ix=stationary_indices(len(yy),20000,1/block,np.random.default_rng(194000+block+(100000 if name=='later' else 0)))
            means,alphas=bootstrap_stats(yy,x,ix)
            bounds.append({'block_months':block,'annual_mean_familywise_ci95':np.quantile(means,[.0125,.9875]).tolist(),'annual_FF3_alpha_familywise_ci95':np.quantile(alphas,[.0125,.9875]).tolist()})
        result[name]={'months':len(a),'annual_arithmetic_mean':mean,'annual_FF3_alpha':alpha,'bootstrap':bounds,'gate':bool(mean>0 and alpha>0 and all(v['annual_mean_familywise_ci95'][0]>0 and v['annual_FF3_alpha_familywise_ci95'][0]>0 for v in bounds))}
    result.update(validated_strategy=False,independent_confirmation=False,leaderboard_admission=False,limits=reg['classification'])
    with (OUT/'results.json').open('x') as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()
