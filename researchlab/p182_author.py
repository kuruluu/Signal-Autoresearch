import json,hashlib,subprocess,sys
from pathlib import Path
import pandas as pd
import numpy as np
from .reality_check import stationary_indices
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/replication_first/p182_author_001'

def pairs(panel):
    if not isinstance(panel.index,pd.PeriodIndex) or panel.index.has_duplicates or not panel.index.equals(pd.period_range(panel.index.min(),panel.index.max(),freq='M')):raise ValueError('Invalid calendar')
    if not np.isfinite(panel[['Skvw','MKT']].to_numpy()).all():raise ValueError('Invalid input')
    return pd.DataFrame({'x':panel.Skvw.shift(1),'y':panel.MKT}).iloc[1:]

def slope(x,y):
    dx=x-x.mean(axis=-1,keepdims=True);dy=y-y.mean(axis=-1,keepdims=True)
    den=(dx*dx).sum(axis=-1)
    if (den<=0).any():raise ValueError('Undefined slope')
    return (dx*dy).sum(axis=-1)/den

def main():
    if (OUT/'results.json').exists():raise ValueError('Preserve results')
    subprocess.run([sys.executable,'-m','unittest','tests.test_p182_author','-q'],cwd=ROOT,check=True)
    reg=json.loads((OUT/'registration.json').read_text());p=ROOT/reg['input']['path'];assert hashlib.sha256(p.read_bytes()).hexdigest()==reg['input']['sha256']
    d=pd.read_excel(p,sheet_name='Monthly',usecols=[0,1,6]);d.columns=['date','MKT','Skvw'];d.index=pd.PeriodIndex(pd.to_datetime(d.date.astype(str),format='%Y%m'),freq='M');d.MKT/=100
    p=pairs(d).loc['1963-08':'2016-12'];assert p.index.equals(pd.period_range('1963-08','2016-12',freq='M'))
    paths=['researchlab/p182_author.py','researchlab/reality_check.py','tests/test_p182_author.py','research/replication_first/p182_author_001/registration.json']
    with (OUT/'analysis_freeze.json').open('x') as f:json.dump({'stage':'Synthetic tests and dates/input hash checked before outcomes','hashes':{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in paths}},f,indent=2)
    x=p.x.to_numpy();y=p.y.to_numpy();beta=float(slope(x,y));bounds=[]
    for block in [3,12,24]:
        ix=stationary_indices(len(p),10000,1/block,np.random.default_rng(182100+block));bounds.append({'block_months':block,'slope_ci95':np.quantile(slope(x[ix],y[ix]),[.025,.975]).tolist()})
    result={'months':len(p),'slope':beta,'intercept':float(y.mean()-beta*x.mean()),'bootstrap':bounds,'negative_effect_gate':bool(beta<0 and all(b['slope_ci95'][1]<0 for b in bounds)),'validated_strategy':False,'independent_confirmation':False,'leaderboard_admission':False,'limits':'Author-data descriptive native-effect test; explicitAug1963targetstart,missinghelpers prevent exactscript match. No outofsampleforecast/fundedCAGR/orders.'}
    with (OUT/'results.json').open('x') as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps(result,indent=2))

if __name__=='__main__':main()
