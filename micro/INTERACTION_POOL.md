# Discovery2 ensemble diagnostic

Freeze trials 001 through 021, all verified before registration. Their
aggregate results have been inspected. Keep original decisions. In each
panel average all 21 full return forecasts and compare to the mean of
their matched baselines. No filtering by direction, performance or panel.
Check the gains of all individuals with a single paired max statistic
across the 21 trials plus ensemble and both panels. Same decision dates,
20,000 shared circular moving block draws, length 8, seed 6201.
Center each gain under the null. Report one-sided family p values using
the maximum raw mean rank improvement. Local diagnostic only because
the inputs and families were chosen after seeing earlier tests.
Report whether any single panel has positive full and incremental rank
correlations each half, mean gain >=.01 and adjusted p <=.05. Preserve
the direction requirement for individual mechanisms. No trading,
promotion or changes to discovery criteria. Require identical dates,
two solvers, individual replay, synthetic positive and null controls.
