# Stock quote forecast v1
Exploratory reuse of the viewed 2023 dividend-matched panel. Freeze all six
tests before scoring. One row per decision date and stock across both legs.
At decision evening use only a valid 09:35 ET snapshot five sessions before
the outcome. Predict next session 09:35 log half-spread bp (valid outcomes
only) or unusable quote indicator (all outcomes, clipped linear probability).
Compare intercept, log midpoint and log half-spread OLS to adding one of
log minimum displayed size, log(1 + ten-second update count), absolute
size imbalance divided by total size. Train pooled on Jan-Jun outcome dates.
Score equal-date MSE reduction Jul-Dec, require positive Q3 and Q4,
>=1% overall, >=70 dates, >=80% prior coverage and scored coverage
conditional on usable priors in test. One-sided centered circular bootstrap
of daily loss differences, ten scored days, 5000 samples seed 935, Bonferroni
six at 5%. No independent confirmation, fills, portfolio claims or promotion.
Record model threshold check separately from statistical verdict.
