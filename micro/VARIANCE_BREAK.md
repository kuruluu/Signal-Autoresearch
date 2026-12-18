# Wave 06 standalone diagnostic

Seven records and five repositories in source_wave06.json. Three papers
reviewed at abstract or preview level, four metadata leads only. Static
method review, no third-party code imported. No worker queue modification.
Chen et al. https://doi.org/10.1016/j.jeconom.2004.02.008 motivates
changing variance. Squared-error segmentation relates to ruptures CostL2.
Hybrid conditional variance procedure and original sample not replicated.
A local variance shift may matter beyond fixed horizon averages.
Use source_test wave 01 SPY HAR baseline including latest daily shock
and lag VIX. Add one scalar. On last 63 completed open returns with
dividends choose a single break minimizing within-segment squared error
of absolute returns, minimum 10 each side, earliest tie. Feature is
log ratio of post to pre mean absolute returns floored at 1e-8.
Always fit one split, no claim a true break exists. Risk only.
Same viewed 2004-23 grid, OLS, 104 mature observations, target next
five open returns log mean square. Require each era before/after 2016
>=300 predictions, >=1% relative MSE gain, positive slope, halves,
all year omissions, best five omitted, one-day delay and p x2 <=.05
using paired centered circular eight-week blocks, seed 911, 5000 draws.
Adjustment local to two eras. No promotion, trading or tuning.
