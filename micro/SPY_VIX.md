# Lagged VIX as an incremental SPY variance predictor

New mechanism transfer from variance_premium_audit and p45_audit.
No inference of replicating an option strategy. Use bounded FRED
VIXCLS from 2004-01-01 through 2023-12-31, hash pinned in script.
Current vintage, not guaranteed as originally published. For a 20:00 ET
decision use only the previous SPY session's observed positive VIX level.
Do not backfill missing observations. Report exclusions. Keep original
phase-zero SPY_RANGE_AUDIT calendar, strong baseline including range,
and next-open five-session log variance target. Exclude missing input
dates from both models and require 104 completed training windows
with exits strictly earlier than decision. Use pre-2016 and 2016 onward
scores separately, omitting crossing forecasts. Expanding OLS and
residual smearing. Add only log VIX. No search for lags or transformations.

Require >=1% log MSE gain, positive chronological halves, positive
excluding every year individually, positive QLIKE gain, median VIX
slope positive, centered circular eight-date block p times two <=.05
in both periods. 5000 draws, seed 911. Report dropping five most
favorable dates. Reconcile two fits, check lag and future invariance,
null and planted inputs, and replay. Viewed historical targets only.
No change to the frozen model or trading authorization.

## Outcome and reverse ablation freeze

No required lag was missing. Original model improvements 7.401% over
497 forecasts and 4.626% over 401. Adjusted p .014 and .0916. Later
second half gain just 0.742%. Both remain positive after removing the
best five dates. Retain as a near miss. No threshold revision.

Before inspecting reverse scores, reuse all decisions, folds, inputs and
gates to measure incremental range conditional on VIX. Also report VIX
versus controls without range and joint versus controls without either.
Apply six-test adjustment for these three comparisons across two periods,
seed 911. Require positive median added coefficients for both features
in the joint test. Verify nested predictions against the original
calculation and independent centered fits. This post-selection ablation
does not replace the original assessment or authorize model changes.

## Conditional evidence and review

Joint range and lagged VIX versus return history improved log MSE
10.716% and 9.217% (six-test p .0156 and .0300). Omitting the five
best dates left 7.535% and 6.523%. VIX alone versus history gained
9.899% and 7.517% (p .0228 and .0732). Range given VIX gained only
0.907% and 1.838% (p .983 and .329). All fits and original forecasts
reconciled and both scripts reproduced exactly.

The downside, VIX and conditional tests suggest checking stronger
comparators before treating a feature as independent. The pair passes
a post-selection historical screen against returns alone. Neither
conditional addition passed both periods. Corrections are local to the
registered families, not the entire search. Preserve this combination
for further diagnostics only. The frozen model, live status and
portfolio rankings remain unchanged.

Reproduction uses the URL and byte digest in spy_vix.py. Cache the
bounded response as micro/state/vix_2004_2023.csv. No raw series is
committed. A revised FRED vintage requires a distinct registration.
