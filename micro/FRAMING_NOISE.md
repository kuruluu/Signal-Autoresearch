# Market framing measurement audit

Xie, Zhang and Gao (2023), Market framing bias and cross-sectional
stock returns, https://doi.org/10.1371/journal.pone.0290500
Local paper 3, pages 3-6. Equation 1 fits stock excess returns to an
intercept, market excess return and its positive part. The absolute
coefficient on the positive part measures the gap. Low gap is expected
to predict higher returns. Monthly Chinese A-shares, 2000-2019,
3804 names, RESSET and CSMAR. Decile sorts and forward excess and
five-factor adjusted returns. Original replication lacks those inputs.
DOWN_BETA.md uses signed 126-day relative exposure for conditional risk,
so it cannot settle this return hypothesis.

Before new market outcomes, test the null of identical true up/down
betas in 1000 synthetic 21-session windows. Seed 819. Require four days
per sign. Shared normally distributed market premium with 1% daily SD.
Nine beta-one names with independent Gaussian residual SD from 0.5%
through 2.5% in equal steps. No expected-return differences. Compare
cross-sectional Spearman correlation of residual SD with absolute gap
and absolute gap divided by its conventional homoskedastic standard
error. Check exact known slopes, independent residualization and
positive rescaling. The standardized version is a diagnostic only.
This simulation cannot establish the cause of the paper's results.
