# Spread errors in basis points

Reproduce DAILY_QUOTE on complete original samples. Keep two fixed
forecast designs. Exponentiate predicted log half spread for absolute
error. For squared error multiply by mean exp training residual only.
Compare equal-date MAE and MSE, report RMSE in bp. Apply original
quarter, coverage, 1% and four-comparison bootstrap gates. Require
positive gains after omitting largest 1% of realized spreads (ceil)
and separately the five most favorable dates per metric. Check
predictions unchanged after masking test outcomes. No trading claims.
