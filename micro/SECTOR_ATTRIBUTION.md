# Common versus relative sector risk errors

Post hoc audit of SECTOR_VARIANCE. Freeze before seeing attribution.
Decompose each date's cross-fund mean squared log variance error into
the square of its mean error and population variance of errors. Check
the latter independently by all pairs of funds. Report paired reductions
in units of total baseline error and relative to each component.
A common error need not be caused by the market. Cross-fund error
measures accuracy of differences and is not a trading return.

For all three comparisons report gain after removing the five dates
with largest positive gross error reductions, fixed forecasts and
remaining baseline denominator. Also report worst year omission and
fraction of dates improving. On the relative component alone require
1% lower error, both halves positive, gain positive after removing
its five strongest dates and one-sided centered eight-date circular
p times three <=.05 (5000 draws seed 906) for a descriptive lead.
Reconcile the complete parent. No change to original failed gates.

## Results and style transfer freeze

Sector replay matched. Joint 1.940% improvement decomposed into 1.842
points shared and 0.099 points relative. Omitting five strongest dates
left 0.198% overall. Relative error fell 0.226% and rose after dropping
its best five dates. No relative comparison passed.

Before inspecting style scores, repeat both calculations on the pinned
direction_transfer cohort. Use the same 251 decisions, training starts
later due to 2017-12-29 warmup boundary. Repeat sectors with the same
shortened history as a diagnostic. Same three comparisons, loss functions
and gates. Style is the prespecified transfer group, aligned sectors
descriptive only. Shared dates and overlapping holdings preclude an
independent replication claim. No pooling across panels.

## Transfer and review

Style joint gain 3.534%, adjusted p .405. Common contribution 3.404
points. Matched-history sector gain 2.412%, adjusted p .343, of which
2.311 points common. Deleting the five most favorable dates in each
panel turned gains into losses of 0.146% and 0.338% respectively.
Adding SPY after own range improved relative style error 1.735% but
adjusted p .142 and total error worsened 0.259%. No comparison passed.
All replays matched. The sector, attribution and transfer checks favor
retaining SPY variance as a standalone research predictor. Do not
propagate its forecasts into ETF rotation on this evidence.
