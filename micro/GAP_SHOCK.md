# Composition of the largest daily gain

Freeze from D.maximum1.gap design question, independently of any repair
answer. Distinct from 21-session persistence and daily SPY selloffs.
At 20:00 ET find the largest raw close-to-close return among the 21
sessions ending today, earliest tie, including all-negative windows.
Decompose that day into log open / prior close and log close / open.
Use their difference (overnight minus intraday) as a sector percentile.
This is a raw price decomposition, potentially including ex-dividend gaps.

Predict the within-sector absolute total return midrank from t+1 open to
t+6 open. Add this one contrast to the six extreme_forecast controls,
maximum daily return rank and 21-day range rank. No coefficient sign
restriction. Apply LOSS_SHOCK's annual rosters, 30-day maturity, missing
label bounds, 32 expanding forecasts per year and rejection criteria
except coefficient sign. Seed 896. Require 1% lower MSE gain, positive
halves and mature subset, adjusted p <=.05 in both years. Check log
identity, ties, scaling, injected and null effects, QR agreement and
repeatability. Reused panels. No independent confirmation or trades.

## Decision

Reject. The repaired proposal matched the target but omitted a rejection
rule. Under the separately registered rule, observed error reduction was
0.01523% in 2022 and -0.00238% in 2023. Both second halves were negative.
Adjusted p values were 0.595 and 1.000. Missing-label bounds did not
approach 1%. The contrast coefficient changed sign. No allocation change.
Exact replay passed twice for the gap design (initial run and replay),
and the shared scorer reproduced the earlier loss results unchanged.
