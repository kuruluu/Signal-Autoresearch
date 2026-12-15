# SPY risk model, unsigned prospective research candidate

The existing forward ledger supports sector ranking rather than scalar
risk. Do not route this through an unrelated ranking trial. No approval,
forward logging, trade or live registration. Preserve the external
attestation requirement and sealed observations. A separate reviewed
scalar protocol is needed before any independent test.

Freeze before scoring. A frozen model can bridge a historical data gap
without updating from intervening observations. Simulate this constraint
using all complete phase-zero SPY_RANGE_AUDIT windows exiting by end
2012, skip three years of refitting, then score the original 401
2016-2023 windows without refits. Test inputs still require the previous
63 daily intervals at each decision. Compare both strong OLS models,
same intercept and training residual smearing, log MSE and QLIKE.
Require >=1% log MSE improvement, both halves and every year omission
positive, positive range coefficient and QLIKE improvement, centered
one-sided circular eight-date p <=.05, seed 907, 5000 draws. Viewed
history. This is a transport diagnostic only.

If the diagnostic passes, save the corresponding coefficient pair fit
to all completed phase-zero windows in the pinned archive through 2023.
Compare affine predictions with centered fits, rebuild input features
from 64 daily records, verify fixed-fit serialization and replay.
No calendar or data approval is implied. Any future inputs must use
only post-2025 sessions. No refitting from sealed history.

## Historical disposition

990 historical fit windows, 401 later forecasts. Log MSE improved
6.318%, halves 7.326% and 4.872%, worst year omission 5.464%, QLIKE
gain 0.02388 and one-sided p .00120. This is conditional on the
historical search. All input vectors reconciled with the scalar source
construction and predictions matched centered regression. Exact replay
passed. The candidate pair uses 1544 windows through December 28 2023.

## Proposed independent protocol, pending external review

Use the existing provisional February 1 2027 XNYS first open and 160
successive nonoverlapping five-session windows. Log both forecasts
after 20:00 ET on the previous session and strictly before entry open,
with as-of source hash and immutable receipt. Each input is 64 consecutive
post-2025 raw SPY SIP sessions through the decision close with ex-date
cash known at decision. Use the saved models without updates. Model
order baseline then range. Slopes in order log mean squares for 5,21,63
close returns, compounded 21-session close return, log mean squares
for 5,21,63 open returns, then for the augmented model only log mean
squared log high/low over five sessions. Return calculations include
cash at the ending session. Prediction is affine log variance.
For QLIKE use exp(prediction + log_smear) as the variance forecast.

First and only readout after 160 consecutive complete outcomes. Use
log mean square of five open-to-open total returns, starting at the
scheduled entry open. Require 1% log MSE improvement, positive halves,
positive QLIKE gain and one-sided centered eight-window circular block
p <=.05 (5000 draws seed 908). Do not skip misses, substitute dates,
inspect intermediate scores or modify the fit. Calendar deviations,
late inputs and corrections require independent review. Do not activate
without an externally approved scalar ledger and reviewed data source.
No forward prices are included in this package.
