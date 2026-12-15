# Forecast-to-order attribution

Post hoc diagnostic of SPY_RANGE_BOOK. Replay the frozen histories.
For both 15 bp schedules and each actual strategy's decision state,
compare both forecasts on the identical NAV, position, available cash
and close. Count the first stage where alternative decisions coincide
(cap, whole shares, available cash, limit miss) or stay distinct.
Next-open availability only diagnoses hypothetical fills, never sizing.
These are one-step comparisons, not counterfactual portfolio histories.
Check actual requested and filled quantities against FIFO ledger orders.

On the original next-open forecast horizon attribute paired squared
log-variance error reduction to each stage for baseline account states.
Compute realized annualized five-session RMS exposure risk for each
capped fractional target as sqrt(mean(weight squared times annualized
realized variance)). Also report this divided by mean target weight
to distinguish exposure from timing. No leverage, retuning or new
portfolio. Reconcile forecast summaries and all 24 historical books.

## Results and decision

Baseline state, next open. Earlier 466 of 1036 decisions coincided at
the cap, 30 more after rounding, 94 after cash constraints, six after
misses, leaving 440 distinct fills. Later the counts were 224, 32, 14,
one and 130 of 401. The other account and delayed cases yielded 425-433
and 130-131 distinct fills. All 48 CSVs matched the original replay.

The cap accounted for 1.68 of 3.85 percentage points of earlier error
reduction and 3.93 of 5.30 later. Distinct fills accounted for 1.48 and
0.45 points. These are signed contributions, not causal estimates.
The single later missed-fill date contributed 0.45 points by itself.

Idealized capped fractional RMS rose from 13.61% to 13.63% earlier and
12.67% to 12.90% later. Per unit of mean exposure it fell from 16.13%
to 16.08% earlier and rose from 14.44% to 14.57% later. The cap obscures
much of the available information but relaxing whole-share constraints
alone is not supported. Preserve the risk forecast for applications
where the decision actually changes. No leverage or optimized target.
