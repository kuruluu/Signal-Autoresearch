# Industry returns to SPY

Revisit wave 04, Hong, Torous and Valkanov (2007)
https://doi.org/10.1016/j.jfineco.2005.09.010
Abstract motivates industry information diffusion over one to two months.
US sectors are broad proxies. This is a joint predictive transfer on reused
data, not the original industries or an independent replication. Distinct
from P185 dispersion, wave 04 stock delay and SPY volatility outcomes.

Freeze before scoring. Use pinned 2017-23 panel. Every 21 sessions from
index 21 at 20 ET, observe trailing 21 open-to-open returns including cash
dividends. Target SPY next open to 21 sessions later including dividends.
Exclude the latest overlapping label. Require 36 mature observations then
refit each decision. Compare expanding mean, ridge on trailing SPY, and
same plus nine sector returns centered across sectors each date. Divide
all returns by fixed .05 for predictors, unpenalized intercept, ridge 36.
No industry selection. Primary metric squared forecast error relative to
SPY-only. Require >1% improvement, positive improvement in both halves,
beat mean, centered paired circular block p x2 <=.05 (3 observations,
20000 draws seed 4061, two comparators). This local correction excludes
past searches. Fewer than 36 test dates blocks study. Synthetic future
perturbation and positive control, alternate solver, independent dividend
sums. No portfolio or promotion. Subsequent work needs new data.
