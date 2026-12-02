import hashlib,json,subprocess,sys,zipfile
from pathlib import Path
import numpy as np
from .p195_cfv import daily_section
from .p196_momentum import monthly,cohorts
from .reality_check import stationary_indices

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/replication_first/p196_transfer_001'


def main():
    if (OUT/'analysis_freeze.json').exists():raise ValueError('Preserve frozen run')
    reg=json.loads((OUT/'registration.json').read_text())
    source=ROOT/reg['input']
    assert hashlib.sha256(source.read_bytes()).hexdigest()==reg['input_sha256']
    subprocess.run([sys.executable,'-m','unittest','tests.test_p196_momentum','-q'],cwd=ROOT,check=True)
    paths=['researchlab/p196_momentum.py','researchlab/p196_run.py','researchlab/p195_cfv.py','researchlab/reality_check.py','tests/test_p196_momentum.py','research/replication_first/p196_transfer_001/registration.json',reg['input']]
    with (OUT/'analysis_freeze.json').open('x') as f:
        json.dump({'stage':'Input verified and synthetic tests passed before outcomes','hashes':{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in paths}},f,indent=2)
    with zipfile.ZipFile(source) as z:text=z.read(z.namelist()[0]).decode()
    daily=daily_section(text,'Average Value Weighted Returns -- Daily').loc[:'2021-12-31']
    profits=cohorts(monthly(daily))
    result={}
    for n,(first,last) in reg['windows'].items():
        a=profits.loc[first:last].to_numpy()
        means=a.mean(0);bounds=[]
        for block in [6,12,24]:
            ix=stationary_indices(len(a),20000,1/block,np.random.default_rng(196001+block+(100000 if n=='later' else 0)))
            draw=a[ix].mean(1)
            bounds.append({'block_months':block,'monthly_mean_ci97_5':np.quantile(draw,[.0125,.9875],axis=0).T.tolist()})
        result[n]={'months':len(a),'columns':['drift','reset'],'monthly_mean_gross_profit':means.tolist(),'bootstrap':bounds,'gate':bool((means>0).all() and all(np.array(b['monthly_mean_ci97_5'])[:,0].min()>0 for b in bounds))}
    result.update(validated_strategy=False,leaderboard_admission=False,orders_placed=False)
    with (OUT/'results.json').open('x') as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()
