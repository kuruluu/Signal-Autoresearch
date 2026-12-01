"""Registered monthly oil predictor diagnostic; no orders."""
from pathlib import Path
import json,hashlib,sys
import numpy as np
import pandas as pd
from .reality_check import stationary_indices
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'research/replication_first/p132_partial_001'

def oil_endpoints(series):
    rows=[]
    for month,g in series.groupby(series.index.to_period('M')):
        g=g.dropna()
        if g.empty or g.iloc[-1]<=0 or (month.end_time.normalize()-g.index[-1]).days>7:raise ValueError('Invalid oil endpoint')
        rows.append((month,float(g.iloc[-1]),str(g.index[-1].date())))
    return pd.DataFrame(rows,columns=['month','oil','endpoint']).set_index('month')

def panel(oil,market):
    expected=pd.period_range(oil.index.min(),oil.index.max(),freq='M')
    if not oil.index.equals(expected) or not market.index.equals(expected):raise ValueError('Missing calendar month')
    x=np.log(oil.oil.shift(1)/oil.oil.shift(2))
    return pd.DataFrame({'x':x,'y':market}).iloc[2:]

def forecasts(f,min_train=120):
    out=[]
    for i in range(min_train,len(f)):
        train=f.iloc[:i];x=np.column_stack([np.ones(i),train.x]);b=np.linalg.lstsq(x,train.y,rcond=None)[0]
        out.append((f.index[i],float(b[0]+b[1]*f.x.iloc[i]),float(train.y.mean())))
    return pd.DataFrame(out,columns=['month','model','mean']).set_index('month')

def slope(x,y):
    dx=x-x.mean(axis=-1,keepdims=True);dy=y-y.mean(axis=-1,keepdims=True)
    return (dx*dy).sum(axis=-1)/(dx*dx).sum(axis=-1)

def freeze():
    r=json.loads((OUT/'registration.json').read_text())
    for p,h in r['hashes'].items():assert hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h
    paths=[Path(__file__),ROOT/'tests/test_p132_oil.py',ROOT/'researchlab/reality_check.py',OUT/'registration.json']
    with (OUT/'analysis_freeze.json').open('x') as f:json.dump({'hashes':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},'stage':'Synthetic calendar and prior-only forecast checks passed before outcomes'},f,indent=2)

def main():
    r=json.loads((OUT/'registration.json').read_text())
    for p,h in {**r['hashes'],**json.loads((OUT/'analysis_freeze.json').read_text())['hashes']}.items():assert hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h
    raw=pd.read_csv(ROOT/'research/replication_first/p132_inputs/DCOILWTICO.csv',parse_dates=[0]);raw=raw.set_index(raw.columns[0]);oil=oil_endpoints(pd.to_numeric(raw.iloc[:,0],errors='coerce'))
    d=pd.read_csv(ROOT/'research/replication_first/p24_inputs/author_daily_2021.csv',parse_dates=['date']).set_index('date').loc['1986':'2020']
    assert d.index.is_unique and raw.index.is_unique and raw.index.max()<pd.Timestamp('2021-01-01')
    if not np.isfinite(d.vwretd).all() or (d.vwretd<=-1).any():raise ValueError('Invalid market returns')
    market=np.log1p(d.vwretd).groupby(d.index.to_period('M')).sum();f=panel(oil,market);pred=forecasts(f);result={}
    for name,start,end in [('historical','1986-03','2003-04'),('later','2008-09','2020-12')]:
        z=f.loc[start:end];x=z.x.to_numpy();y=z.y.to_numpy();b=float(slope(x,y));ci=[]
        if name=='later':
            q=pred.loc[z.index];loss=(y-q['mean'].to_numpy())**2-(y-q.model.to_numpy())**2
            model_mse=float(np.mean((y-q.model.to_numpy())**2));mean_mse=float(np.mean((y-q['mean'].to_numpy())**2))
        for block in [3,12,24]:
            ix=stationary_indices(len(z),10000,1/block,np.random.default_rng(132000+block))
            item={'block_months':block,'slope_ci95':np.quantile(slope(x[ix],y[ix]),[.025,.975]).tolist()}
            if name=='later':item['loss_improvement_ci95']=np.quantile(loss[ix].mean(1),[.025,.975]).tolist()
            ci.append(item)
        value={'months':len(z),'slope':b,'bootstrap':ci,'negative_slope_gate':bool(all(v['slope_ci95'][1]<0 for v in ci))}
        if name=='later':value.update(model_mse=model_mse,mean_mse=mean_mse,raw_mse_gain=1-model_mse/mean_mse,forecast_gate=bool(model_mse<mean_mse and all(v['loss_improvement_ci95'][0]>0 for v in ci)))
        result[name]=value
    assert result['historical']['months']==206 and result['later']['months']==148
    result['advance']=bool(result['historical']['negative_slope_gate'] and result['later']['negative_slope_gate'] and result['later']['forecast_gate']);result['strategy_validated']=False
    oil.to_csv(OUT/'oil_endpoints.csv');f.join(pred).to_csv(OUT/'forecast_panel.csv')
    (OUT/'results.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))

if __name__=='__main__':freeze() if '--freeze' in sys.argv else main()
