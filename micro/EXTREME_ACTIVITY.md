# Do extreme moves add information about tomorrow's activity?

Freeze before inspecting scores. Follow D.maximum1.liquidity's prior
activity and absolute return controls. Use both series together as the
baseline from ACTIVITY_FORECAST. One joint addition, sector percentiles
of largest daily return, largest negative return magnitude (negative
minimum, no clipping), and position of the largest absolute move in the
21 close returns through today (oldest=0, newest=20, earliest tie).
The motivation is persistent attention following unusually large moves.
No individual feature selection or threshold search.

Keep the previous decision clock, two static rosters, next-session
volume and transaction count relative to trailing 20-day means,
sector weighting, 12 training dates followed by 37 forecasts per year,
unknown-label bounds, corrected p and seed 893. Require conservative
MSE reduction >=1%, both halves and each scoring-sector omission
positive, centered circular four-date block p times four <=.05 in
both years per target. Reproduce previous scores, compare rank features
to scalar implementation, retain injected and null controls and replay.
Exploratory data only. Neither target measures fills or profitability.

## Result and three-study review

Reject both targets. Observed relative MSE reductions were 0.0144% and
0.1157% for volume and -0.0169% and 0.0067% for counts in 2022 and 2023
respectively. Minimum adjusted p was 0.238. Even optimistic held-out bounds
were below 0.12%. Scalar ranks, synthetic controls, original forecasts
and exact replay passed. Nemotron named the controls, but its suggested
opening evaluation cannot observe full-day activity. Score only after
the next close and train on strictly earlier completed sessions.

LOSS_SHOCK, GAP_SHOCK and this test each failed on practical magnitude
before considering multiple testing. Relaxing significance cannot fix
that. These results concern incremental information under specific
linear specifications on overlapping data, not three independent
replications. Retain own-history controls. Retire standalone extreme
variants on these panels. For new studies, separate predictor time,
first possible entry, label completion and first usable training time.
Require a measured downstream benefit before funding an activity proxy.
