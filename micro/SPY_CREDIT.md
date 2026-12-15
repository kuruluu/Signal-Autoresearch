# Credit deterioration and subsequent SPY performance

The FRED BAMLH0A0HYM2 request for 1997 through 2023 started Dec 18, 2023. Insufficient history, no scores. Use a distinct corporate spread proxy BAA10Y whose bounded file spans Jan 2 1997 through Dec 29 2023. Current vintage only. No assumption of point-in-time availability.

Before scoring, register a negative coefficient for a 21-session increase in BAA10Y ending five SPY sessions before the 20:00 ET decision. Hypothesis is slower transmission of financing stress to equities. Exact dates only, no imputation. Use the phase-zero nonoverlapping calendar of spy_range_audit, next through sixth open returns with intervening cash. Control for lag-one-session log VIX, five-day log range variance, trailing 21-day return and lagged spread level at start of change. Common sample constrained by VIX history from 2004. Compare expanding intercept OLS to these controls and historical mean. At least 104 strictly matured windows. Split at 2016, omit crossing forecasts.

Require >=1% MSE improvement vs controls, positive vs mean, negative median coefficient and one-sided centered eight-window block p <= .025 in each period. Use spy_term.score seed 914 and 5000 draws, overriding sign and thresholds explicitly. Report exact-match coverage. Verify QR, planted and null features, prefix invariance and replay. Exploration on viewed outcomes only. No execution or threshold tuning.

## Disposition

Reject. Exact matches on 990 of 1005 candidate dates. After training, embargo and period split, 490 earlier and 393 later forecasts. Median slopes were negative as hypothesized. MSE increased 2.045% and 0.442% against controls and 6.522% and 0.869% against history. No directional allocation. Two runs matched with QR, synthetic and prefix checks. To reproduce, store the bounded URL in spy_credit.py locally as ignored micro/state/baa_bounded.csv and use existing SPY and VIX sources. Availability of this vintage in future is unknown.
