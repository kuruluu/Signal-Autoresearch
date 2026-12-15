# Range forecast sensitivity to the daily data source

Freeze before inspecting source differences. Use the cached Alpaca SIP
raw daily SPY bars 2017 through 2023 pinned by overnight_transfer, cash
from the engine archive. Compare Yahoo for identical dates. Validate
calendar, OHLC, cash ex-dates and digest. Record quote discrepancies as
daily field differences in bp, not executable quote estimates.

Fit each source independently with the strong SPY_RANGE_AUDIT features,
including open and close risk histories. Preserve original decision
grid by taking original phase zero dates with at least 63 prior intervals
inside the 2017-2023 overlap. Train on 104 or more completed windows,
exit strictly before decision. Evaluate on identical dates and apply
SPY_RANGE_STABILITY criteria to both. Require positive improvement
after excluding 2020 from scoring. Also compute the original long
Yahoo training history on those same test dates to isolate warmup
sensitivity. No pooling or inference of independent confirmation.
Verify independently built features and targets, two regression
implementations and exact replay. No allocation or trading changes.

## Outcome and discrepancy sensitivity freeze

Across 233 forecasts, matched Yahoo and SIP gains were 5.095% and
4.813%. Long-history Yahoo gained 4.554%. All passed. The 95th
percentile high and low differences were each below 0.13 bp but the
largest low discrepancy reached 442.65 bp on August 17 2017.
This does not determine which record is correct.

Post hoc sensitivity. Flag any session with absolute SIP / Yahoo
difference above 25 bp on any OHLC field. Drop a training or test row
if a flagged session touches an input or outcome. Check opens and closes
from t-63 to t, highs and lows t-4 to t, and opens t+1 to t+6.
Keep the original grid. Require at least 104 retained mature training
rows. Compare on common surviving dates only. Exclusions use retrospective
discrepancies including labels, never an executable filter. Recompute
descriptive stability, no replacement observations or new significance.

## Discrepancy result and three-study review

20 sessions exceeded 25 bp in at least one field, removing 55 windows.
178 scored decisions remained starting February 5 2020. Both sources
showed about 10.64% improvement on this selected subset and above 5.7%
after dropping its five strongest dates. This cannot be compared directly
to the original gain because both training and test dates changed.
No claim that filtering improves live performance or resolves the
discrepancies. The original 233 matched decisions remain primary.

Phase, source and discrepancy results support retaining the five-day
range predictor for SPY variance. They share data, so none supplies an
unseen confirmation. Both scripts replayed exactly. The failed timing
and funded decisions remain unchanged.
