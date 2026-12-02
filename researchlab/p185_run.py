"""Run the preregistered P185 revised-vintage reconstruction."""
import csv
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import zipfile
import numpy as np
import pandas as pd
from .p185_dispersion import monthly_grid, dispersion, forward_target, forecasts
from .reality_check import stationary_indices

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'research/replication_first/p185_dispersion_001'


def load_inputs():
    audit = ROOT / 'research/replication_first/p185_audit'
    with zipfile.ZipFile(audit / '100portfolios_20220331.zip') as z:
        grid = monthly_grid(z.read(z.namelist()[0]).decode())
    # Only the registered range; excluded earlier sparse grid is not imputed.
    grid = grid.loc['1963-04':'2021-12']
    x = dispersion(grid)
    with zipfile.ZipFile(audit / 'market_20220327.zip') as z:
        text = z.read(z.namelist()[0]).decode()
    rows = [r for r in csv.reader(io.StringIO(text))
            if r and len(r[0].strip()) == 6 and r[0].strip().isdigit()]
    market = pd.DataFrame([[float(r[1])/100, float(r[4])/100] for r in rows],
                          index=pd.PeriodIndex([r[0].strip() for r in rows], freq='M'),
                          columns=['excess', 'rf']).loc[x.index]
    if not np.isfinite(market.to_numpy()).all():
        raise ValueError('Incomplete market inputs')
    y = np.log1p(market.excess + market.rf) - np.log1p(market.rf)
    return x, y


def slope(x, y):
    xc = x - x.mean(); yc = y - y.mean()
    return float(np.dot(xc, yc) / np.dot(xc, xc))


def main():
    if (OUT / 'analysis_freeze.json').exists() or (OUT / 'results.json').exists():
        raise ValueError('Preserve frozen run; inspect before any restart')
    reg = json.loads((OUT / 'registration.json').read_text())
    for p, h in reg['inputs'].items():
        assert hashlib.sha256((ROOT / p).read_bytes()).hexdigest() == h
    # Check parsed portfolio values, then load directly from verified archives.
    for zname, cname in [('100portfolios_20220331.zip', '100portfolios_20220331.csv'),
                         ('market_20220327.zip', 'market_20220327.csv')]:
        audit = ROOT / 'research/replication_first/p185_audit'
        with zipfile.ZipFile(audit / zname) as z:
            raw = z.read(z.namelist()[0])
            if cname.startswith('100'):
                pd.testing.assert_frame_equal(monthly_grid((audit/cname).read_text()), monthly_grid(raw.decode()))
            else:
                assert (audit / cname).read_bytes() == raw
    subprocess.run([sys.executable, '-m', 'unittest', 'tests.test_p185_dispersion', '-q'],
                   cwd=ROOT, check=True)
    paths = ['researchlab/p185_dispersion.py', 'researchlab/p185_run.py',
             'researchlab/reality_check.py', 'tests/test_p185_dispersion.py',
             'research/replication_first/p185_dispersion_001/registration.json']
    with (OUT / 'analysis_freeze.json').open('x') as f:
        json.dump({'stage': 'Tests and source hashes checked before predictive outcomes',
                   'hashes': {p: hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in paths}}, f, indent=2)
    x, y = load_inputs()
    result = {'native_method_effect': {}, 'forecast': {}, 'validated_strategy': False,
              'leaderboard_admission': False, 'independent_confirmation': False}
    for h in reg['native_effect']['horizons']:
        target = forward_target(y, h)
        last = pd.Period('2013-12', freq='M') - h
        p = pd.DataFrame({'x': x, 'y': target}).loc['1963-06':last]
        assert p.notna().all().all()
        xx = p.x.to_numpy(); yy = p.y.to_numpy(); bounds = []
        for block in [12, 24, 60]:
            ix = stationary_indices(len(p), 20000, 1/block, np.random.default_rng(185000+h*1000+block))
            bx = xx[ix]; by = yy[ix]
            bx -= bx.mean(axis=1, keepdims=True); by -= by.mean(axis=1, keepdims=True)
            slopes = (bx*by).sum(1)/(bx*bx).sum(1)
            bounds.append({'block_months': block, 'slope_familywise_ci95': np.quantile(slopes, [.025/7, 1-.025/7]).tolist()})
            del ix, bx, by
        b = slope(xx, yy)
        result['native_method_effect'][str(h)] = {'observations': len(p), 'slope': b,
            'bootstrap': bounds, 'gate': bool(b < 0 and all(v['slope_familywise_ci95'][1] < 0 for v in bounds))}
        print('effect horizon', h, 'done', flush=True)
    for h in reg['forecast']['horizons']:
        panel = forecasts(x, y, h)
        panel.to_csv(OUT / f'forecast_h{h}.csv')
        windows = {}
        for n, first, end in [('historical', '1983-07', '2013-12'), ('later', '2017-01', '2021-12')]:
            start = pd.Period(first, freq='M') - 1
            stop = pd.Period(end, freq='M') - h
            p = panel.loc[start:stop]
            assert p.index.equals(pd.period_range(start, stop, freq='M'))
            assert p[['actual', 'forecast', 'mean']].notna().all().all()
            base = (p.actual-p['mean'])**2; model = (p.actual-p.forecast)**2
            loss = (base-model).to_numpy(); bounds = []
            for block in [12, 24, 60]:
                ix = stationary_indices(len(p), 20000, 1/block, np.random.default_rng(185000+h*1000+block+(100000 if n=='later' else 0)))
                bounds.append({'block_months': block, 'loss_improvement_familywise_ci95': np.quantile(loss[ix].mean(1), [.025/4, 1-.025/4]).tolist()})
            r2 = float(1-model.sum()/base.sum())
            windows[n] = {'forecasts': len(p), 'R2OS': r2, 'mean_loss_improvement': float(loss.mean()),
                'bootstrap': bounds, 'gate': bool(r2>0 and all(v['loss_improvement_familywise_ci95'][0]>0 for v in bounds))}
        result['forecast'][str(h)] = windows
        print('forecast horizon', h, 'done', flush=True)
    result['limitations'] = 'Revised-vintage inputs, explicit log-gross ratio convention and reconstructed market proxy; not exact numerical/PIT replication. Conditional fixed-loss bootstrap, short later sample, viewed history. No funded returns, financing, costs or execution validation.'
    with (OUT / 'results.json').open('x') as f:
        json.dump(result, f, indent=2, allow_nan=False)
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
