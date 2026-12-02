"""Registered paired original US industry-neutral and industry BAB test."""
from pathlib import Path
import hashlib,json,sys
import numpy as np
import pandas as pd
from openpyxl import load_workbook
from .reality_check import stationary_indices
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/replication_first/p172_author_001'
DATA=ROOT/'research/replication_first/p172_audit/original.xlsx'

def freeze():
    meta=json.loads((ROOT/'research/replication_first/p172_audit/completion.json').read_text())
    assert hashlib.sha256(DATA.read_bytes()).hexdigest()==meta['source']['sha256']
    paths=[Path(__file__),DATA,OUT/'registration.json',ROOT/'researchlab/reality_check.py']
    with (OUT/'analysis_freeze.json').open('x') as f:
        json.dump({'stage':'Original selected D/I paired decimal returns only',
                   'hashes':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}},f,indent=2)

def run():
    for p,h in json.loads((OUT/'analysis_freeze.json').read_text())['hashes'].items():
        assert hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h,p
    s=load_workbook(DATA,read_only=True,data_only=True)['Data']
    assert s['D12'].value=='Industry-neutral BAB' and s['D13'].value=='Equal weighted'
    assert s['I12'].value=='Industry BAB'
    months=[];values=[]
    for row in s.iter_rows(min_row=14,max_col=9):
        d=row[0].value
        if isinstance(d,(int,float)) and 192904<=d<=201212:
            selected=[row[3],row[8]]
            assert all(c.data_type=='n' and isinstance(c.value,(int,float)) and np.isfinite(c.value) and '%' in c.number_format for c in selected)
            months.append(pd.Period(str(int(d)),freq='M'))
            values.append([c.value for c in selected])
    assert pd.PeriodIndex(months).equals(pd.period_range('1929-04','2012-12',freq='M'))
    x=np.asarray(values,float);assert x.shape==(1005,2)
    x=np.c_[x,x[:,0]-x[:,1]];names=['industry_neutral','industry_only','neutral_minus_industry']
    bounds=[]
    for block in [3,12,24]:
        ix=stationary_indices(len(x),10000,1/block,np.random.default_rng(172000+block))
        bounds.append({'block_months':block,'annual_arithmetic_mean_ci95':dict(zip(names,np.quantile(x[ix].mean(1)*12,[.025,.975],axis=0).T.tolist()))})
    mean=x.mean(0)*12
    primary=bool(mean[0]>0 and all(z['annual_arithmetic_mean_ci95'][names[0]][0]>0 for z in bounds))
    comparison=bool(mean[2]>0 and all(z['annual_arithmetic_mean_ci95'][names[2]][0]>0 for z in bounds))
    result={'months':len(x),'window':['1929-04','2012-12'],'annual_arithmetic_gross_mean':dict(zip(names,mean.tolist())),
            'sharpe':dict(zip(names,(x.mean(0)/x.std(0,ddof=1)*np.sqrt(12)).tolist())),
            'bootstrap':bounds,'primary_gate':primary,'paired_gate':comparison,'advance':primary and comparison,
            'exact_fullsample_replication':False,'independent_confirmation':False,'strategy_validated':False}
    with (OUT/'results.json').open('x') as f:json.dump(result,f,indent=2)
    print(json.dumps(result,indent=2))

if __name__=='__main__':freeze() if '--freeze' in sys.argv else run()
