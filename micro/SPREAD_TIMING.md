# Timing versus persistent spread differences

Viewed DAILY_QUOTE panels. Retain complete records for stocks with at
least two Jan-Jun training outcomes. Same test dates July through December
by outcome. Compare quote only vs plus daily inputs under three designs.
Pooled OLS on this subset as benchmark, stock fixed effects using only
training means, then changes between successive complete test observations
of each stock using those same fixed effects slopes. No test re-fitting.
Decompose pooled squared error into date-weighted within-stock and
between-stock components. Reconcile sum. For fixed effects and changes
require >=1% equal-date MSE improvement, positive Q3 and Q4, >=70 dates,
centered ten-date circular bootstrap 5000 draws seed 935, four-test
adjusted p <=.05. Report coverage. Change measurements may be weeks
apart. No trading, independent validation or execution claims.
