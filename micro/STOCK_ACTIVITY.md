# Stock activity 1

Predeclare three exploratory hypotheses before inspecting outcomes. The historical
stock reversal and momentum work already viewed these dates. Use repaired
December 2022 cohort, 2023 five-session stride and stock_revisit exclusions.
Keep all eligible names per sector. Exclude structural actions known at decision
as in stock_revisit. Do not remove unknown endpoints. Require positive counts
and volume. Report 37 dates with equally weighted sectors and bounded unknowns.

At 20:00 ET on t, define C and V as log ratios of transaction count and share
volume to the respective preceding 20-session means, excluding t. Define R as
raw close return from t-1 to t. Use prior 20-session raw close volatility ending
t-1, |R|, R, prior mean dollar volume, V and 20-session momentum as rank controls.
All cross-sectional calculations use only that date and sector. Forecast t+1 to
t+6 open total returns including ex-date cash. No prediction uses future rows.

1. C predicts larger absolute returns beyond controls (attention persistence).
2. -R times max(C-V,0) predicts signed returns (reversal after unusually many
   small prints). Also control for C and max(C-V,0).
3. R times max(V-C,0) predicts signed returns (continuation with larger prints).
   Also control for C and max(V-C,0).

Size proxies are relative to a moving baseline. No identification of trader type.
Residualize predictor ranks against the controls, verify via least squares and
compute correlation bounds with unknown outcomes. A constant residual contributes
zero. Simultaneously resample whole dates in circular blocks of four, 5000
draws seed 711. Use centered one-sided p-values times three. A lead requires
mean lower bound >=0.01, both halves and each leave-one-sector-out lower mean
positive, and adjusted p <=0.05. Overlapping historical research and few blocks
preclude confirmation. No strategy, ranking or orders.

## Results

All 37 previously viewed dates and 11 sectors matched the repaired panel.
17,865 observed outcomes and 16 uncertain outcomes entered the bounds.
The effective time sample is 37 decisions. Cross-sectional stock counts do
not multiply the number of independent time observations.

Attention had a residual rank correlation bounded between 0.01286 and
0.01637 for the observed sample. The lower endpoint was positive in both
halves and all sector omissions, but its 95% date-block interval ranged from
-0.00346 to 0.02972 and adjusted p was 0.203. It missed the registered lead
criterion. Both trade-size interactions changed sign between halves. No
promotions. Further attention work needs an independent time sample with
the same controls. Neither a new threshold nor a sign change is justified.

Two guarded single-thread runs of python micro/stock_activity.py reproduced
the aggregate file. The script checks positive and constant synthetic inputs
and independently solves the within-cell projection. The endpoint bounds
describe missing rank uncertainty separately from time sampling uncertainty.
Dividends are included in the forward target. Raw close predictors may still
reflect ex-dividend price changes. No portfolio simulation was performed.
