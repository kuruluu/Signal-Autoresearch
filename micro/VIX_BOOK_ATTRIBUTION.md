# Exposure and timing decomposition

Post hoc diagnostic. Replay actual SPY_VIX_BOOK order CSVs for all 40
books without using the sizing simulator. At each execution open take
pre-trade NAV including outstanding claims. Five-session net return
equals post-trade SPY notional over pre-trade NAV times SPY total
return less fees over pre-trade NAV. Include final liquidation cost in
the last interval. Check final wealth, fees, fills, turnover and CAGR.

Decompose joint minus history log growth in annualized basis points
into mean weight difference times mean SPY return, covariance of the
weight difference with SPY return, negative fee difference and exact
log-minus-arithmetic residual. Use population covariance. Also partition
gross arithmetic differences into positive and nonpositive SPY intervals
and, separately, positive rebounds following a prior five-session SPY
total open return <= -2% through decision open. Rebound classification
is retrospective only. Report mean active weight and number of rebound
windows. Verify identities on flat, constant-exposure and timing controls.
No new position rule or claim of causal attribution.

## Results

All 40 histories reconciled twice. At 15 bp next open the annualized
joint minus history log growth gaps were -36.87 and -56.34 bp.
Contributions in order earlier and later were exposure -6.28/-4.46,
timing -28.23/-40.71, costs -5.33/-10.97 and compounding +2.97/-0.19.
Timing was negative across all eight scenarios including zero cost.

The 46 earlier and 36 later rebound windows had mean joint weight
differences of -2.03 and -3.98 percentage points versus -0.73 and
-0.31 across all windows. Their contributions to gross annualized
arithmetic differences were -44.64 and -34.19 bp. This is an overlapping
partition of exposure and timing, never an additional penalty. Earlier
nonpositive market windows offset 30.42 bp while later ones lost 19.73 bp.
A rebound is known only after the fact. Do not trade this retrospective
subset. A separate prospective mechanism would need to predict returns
conditional on information available before the sizing decision.
