"""Registered current-versus-stale-price US value-factor gross comparison."""
from pathlib import Path
from datetime import datetime
import hashlib,base64,json,sys
import numpy as np
import pandas as pd
from openpyxl import load_workbook
from .reality_check import stationary_indices
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'research/replication_first/p173_external_001'

def freeze():
    r=json.loads((OUT/'registration.json').read_text());data=ROOT/r['source']
    assert base64.b32encode(hashlib.sha1(data.read_bytes()).digest()).decode()==r['source_sha1_base32']
    paths=[Path(__file__),data,OUT/'registration.json',ROOT/'researchlab/reality_check.py']
    with (OUT/'analysis_freeze.json').open('x') as f:
        json.dump({'stage':'Only US HML Devil/HML FF, paired windows, no alpha/control variants',
                   'hashes':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}},f,indent=2)

def run():
    for p,h in json.loads((OUT/'analysis_freeze.json').read_text())['hashes'].items():
        assert hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h,p
    r=json.loads((OUT/'registration.json').read_text())
    w=load_workbook(ROOT/r['source'],read_only=True,data_only=True);series={}
    for name in ['HML Devil','HML FF']:
        s=w[name];assert s['Y19'].value=='USA';dates=[];values=[]
        for row in s.iter_rows(min_row=20,max_col=25):
            if not isinstance(row[0].value,str):continue
            try:d=datetime.strptime(row[0].value,'%m/%d/%Y')
            except ValueError:continue
            if d.year<1950 or d>datetime(2022,1,31):continue
            c=row[24];assert isinstance(c.value,(int,float)) and np.isfinite(c.value)
            assert '%' in c.number_format
            dates.append(pd.Period(d,freq='M'));values.append(c.value)
        series[name]=pd.Series(values,index=pd.PeriodIndex(dates))
    f=pd.DataFrame(series);windows={}
    for n,(start,end) in r['windows'].items():
        z=f.loc[start:end]
        assert z.index.equals(pd.period_range(start,end,freq='M')) and np.isfinite(z.to_numpy()).all()
        windows[n]=z
    results={};names=['current_price','stale_price','current_minus_stale']
    for n,z in windows.items():
        a=z.to_numpy();x=np.c_[a,a[:,0]-a[:,1]];bounds=[]
        seed=173000 if n=='original_metadata' else 173100
        for block in [3,12,24]:
            ix=stationary_indices(len(x),10000,1/block,np.random.default_rng(seed+block))
            bounds.append({'block_months':block,'annual_arithmetic_mean_ci95':dict(zip(names,np.quantile(x[ix].mean(1)*12,[.025,.975],axis=0).T.tolist()))})
        means=x.mean(0)*12
        gate=bool(all(means[i]>0 and all(v['annual_arithmetic_mean_ci95'][names[i]][0]>0 for v in bounds) for i in [0,2]))
        results[n]={'months':len(x),'annual_arithmetic_gross_mean':dict(zip(names,means.tolist())),
                    'sharpe':dict(zip(names,(x.mean(0)/x.std(0,ddof=1)*np.sqrt(12)).tolist())),
                    'bootstrap':bounds,'practical_gross_gate':gate}
    final={'windows':results,'advance':all(v['practical_gross_gate'] for v in results.values()),
           'native_conditional_alpha_tested':False,'independent_confirmation':False,'strategy_validated':False}
    with (OUT/'results.json').open('x') as f:json.dump(final,f,indent=2)
    print(json.dumps(final,indent=2))

if __name__=='__main__':freeze() if '--freeze' in sys.argv else run()
