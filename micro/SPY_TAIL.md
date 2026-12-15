# Empirical lower-tail forecasts from SPY range and lagged VIX

Viewed pre-2024 history only. Diagnostic distinct from a fixed 2% loss
event. Estimate the tenth percentile of five-session SPY total return
from next to sixth open. Use all identical spy_vix.run decision dates
(20:00 ET, prior session VIX only), exp of smeared log daily variance
times five under a square root. Use separate historical normalized
returns per model. Require 104 earlier forecasts with exit strictly
before decision, retain earlier records across the 2016 split. Multiply
today's scale by the empirical tenth percentile (inverted CDF, first
order statistic at cumulative fraction >=.1). Include unscaled expanding
historical quantile for context. No new data, no frozen model edits.

Score pinball loss at .10 on matching dates. Compare joint range + VIX
against return history, history + range, history + VIX. For each comparison
require >=1% reduction, positive in both chronological halves, lower loss
than unscaled history, breach rate within 3 percentage points of 10%,
and one-sided centered circular bootstrap p times six <=.05 in both eras.
5000 draws, length eight decisions, seed 816. Report unconditional and
joint breach rates, joint gains and sample sizes. All three comparisons
must pass before considering separate research. No portfolio or orders.
