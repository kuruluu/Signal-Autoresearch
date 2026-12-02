"""Registered US QMJ increments from the original publisher supplement."""
from pathlib import Path
from datetime import datetime,date
import hashlib,json,sys
import numpy as np
import pandas as pd
from openpyxl import load_workbook
from .reality_check import stationary_indices

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/replication_first/p171_author_001'
DATA=ROOT/'research/replication_first/p171_audit/publisher2018_supplement.xlsx'

def freeze():
    registration=json.loads((OUT/'registration.json').read_text())
    assert hashlib.sha256(DATA.read_bytes()).hexdigest()==registration['source_sha256']
    paths=[Path(__file__),DATA,OUT/'registration.json',OUT/'registration_addendum.json',ROOT/'researchlab/reality_check.py']
    with (OUT/'analysis_freeze.json').open('x') as f:
        json.dump({'stage':'Original publisher Plots Ret B dates/D US QMJ only; decimal increments; no alternate outcomes',
                   'hashes':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}},f,indent=2)

def run():
    for p,h in json.loads((OUT/'analysis_freeze.json').read_text())['hashes'].items():
        assert hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h,p
    w=load_workbook(DATA,read_only=True,data_only=False);s=w['Plots Ret']
    assert s['B4'].value=='DATE' and s['D4'].value=='QMJ'
    assert s['H5'].value=='=D5' and s['H6'].value=='=H5+D6'
    months=[];values=[]
    for row in s.iter_rows(min_row=5,max_col=4):
        d=row[1].value
        if isinstance(d,(int,float)) and 19000101 <= d <= 20161231:
            c=row[3];assert c.data_type=='n' and ('%' in c.number_format or c.number_format=='General')
            assert isinstance(c.value,(int,float)) and np.isfinite(c.value)
            months.append(pd.Period(datetime.strptime(str(int(d)), '%Y%m%d'),freq='M'));values.append(c.value)
    assert pd.PeriodIndex(months).equals(pd.period_range('1957-07','2016-12',freq='M'))
    x=np.asarray(values,float);assert len(x)==714
    ci=[]
    for block in [3,12,24]:
        ix=stationary_indices(len(x),10000,1/block,np.random.default_rng(171000+block))
        ci.append({'block_months':block,'annual_arithmetic_mean_ci95':np.quantile(x[ix].mean(1)*12,[.025,.975]).tolist()})
    result={'months':len(x),'window':['1957-07','2016-12'],
            'annual_arithmetic_gross_spread':float(x.mean()*12),
            'sharpe':float(x.mean()/x.std(ddof=1)*np.sqrt(12)),
            'bootstrap':ci,'historical_effect_gate':bool(x.mean()>0 and all(v['annual_arithmetic_mean_ci95'][0]>0 for v in ci)),
            'exact_native_table_replication':False,'independent_confirmation':False,'strategy_validated':False}
    with (OUT/'results.json').open('x') as f:json.dump(result,f,indent=2)
    print(json.dumps(result,indent=2))

if __name__=='__main__':freeze() if '--freeze' in sys.argv else run()
