"""Registered one-component technical-indicator forecast replication."""
from pathlib import Path
import hashlib, io, json, sys, zipfile
import numpy as np
import pandas as pd
from .reality_check import stationary_indices

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'research/replication_first/p140_native_001'
PACKAGE = ROOT / 'research/replication_first/p140_audit/native_package.zip'

def one_forecast(x, y, sign=1):
    """Fit PCA and predictive OLS using completed months only."""
    x = np.asarray(x, float)
    y = np.asarray(y, float)
    scale = x.std(axis=0, ddof=1)
    if (scale <= 0).any():
        raise ValueError('Constant predictor')
    z = (x - x.mean(axis=0)) / scale
    z -= z.mean(axis=0)  # MATLAB princomp centers its input.
    _, _, vt = np.linalg.svd(z, full_matrices=False)
    score = z @ (sign * vt[0])
    design = np.column_stack([np.ones(len(y)-1), score[:-1]])
    beta = np.linalg.lstsq(design, y[1:], rcond=None)[0]
    return float(beta[0] + beta[1]*score[-1])

def forecasts(x, y, initial=181):
    x, y = np.asarray(x, float), np.asarray(y, float)
    if x.ndim != 2 or y.shape != (len(x),) or not np.isfinite(x).all() or not np.isfinite(y).all() or not 3 <= initial < len(y):
        raise ValueError('Invalid observations')
    return (np.array([one_forecast(x[:k], y[:k]) for k in range(initial, len(y))]),
            np.array([y[:k].mean() for k in range(initial, len(y))]))

def check_package():
    registration = json.loads((OUT/'registration.json').read_text())
    assert hashlib.sha256(PACKAGE.read_bytes()).hexdigest() == registration['package_sha256']

def freeze():
    check_package()
    paths = [Path(__file__), ROOT/'tests/test_p140_native.py', ROOT/'researchlab/reality_check.py', OUT/'registration.json']
    with (OUT/'analysis_freeze.json').open('x') as f:
        json.dump({'stage':'Synthetic timing, PCA, sign, and baseline checks passed before outcomes',
                   'hashes':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}}, f, indent=2)

def main():
    check_package()
    for p, h in json.loads((OUT/'analysis_freeze.json').read_text())['hashes'].items():
        assert hashlib.sha256((ROOT/p).read_bytes()).hexdigest() == h
    with zipfile.ZipFile(PACKAGE) as z:
        wb = z.read('Returns_econ_tech_results.xls')
    yframe = pd.read_excel(io.BytesIO(wb), sheet_name='Equity premium', header=None, usecols='A:B', skiprows=288, nrows=733)
    xframe = pd.read_excel(io.BytesIO(wb), sheet_name='Technical indicators', header=None, usecols='A:O', skiprows=288, nrows=733)
    dates = pd.period_range('1950-12','2011-12',freq='M')
    for frame in [yframe, xframe]:
        got = pd.PeriodIndex(pd.to_datetime(frame.iloc[:,0].astype(int).astype(str),format='%Y%m'),freq='M')
        assert got.equals(dates)
    x = xframe.iloc[:,1:].to_numpy(float)
    y = yframe.iloc[:,1].to_numpy(float)*100
    assert x.shape == (733,14) and np.isin(x,[0,1]).all()
    pred, mean = forecasts(x,y)
    actual = y[181:]
    model_mse = float(np.square(actual-pred).mean())
    mean_mse = float(np.square(actual-mean).mean())
    r2 = 100*(1-model_mse/mean_mse)
    saved = pd.read_excel(io.BytesIO(wb),sheet_name='Out-of-sample results',header=None,usecols='C',skiprows=41,nrows=1)
    target = float(saved.iloc[0,0])
    loss = np.square(actual-mean)-np.square(actual-pred)
    intervals = []
    for block in [3,12,24]:
        ix = stationary_indices(len(loss),10000,1/block,np.random.default_rng(140000+block))
        intervals.append({'block_months':block,'mean_loss_improvement_ci95':np.quantile(loss[ix].mean(1),[.025,.975]).tolist()})
    match = abs(r2-target) <= 1e-8
    result = {'forecast_months':len(pred),'r2os_percentage_points':r2,'author_saved_target':target,
              'abs_difference_pp':abs(r2-target),'numerical_match':match,'model_mse':model_mse,'mean_mse':mean_mse,
              'bootstrap':intervals,'advance':bool(match and model_mse<mean_mse and all(v['mean_loss_improvement_ci95'][0]>0 for v in intervals)),
              'strategy_validated':False,'independent_confirmation':False}
    (OUT/'results.json').write_text(json.dumps(result,indent=2))
    pd.DataFrame({'actual':actual,'model':pred,'mean':mean},index=dates[181:]).to_csv(OUT/'forecast_panel.csv')
    print(json.dumps(result,indent=2))

if __name__ == '__main__':
    freeze() if '--freeze' in sys.argv else main()
