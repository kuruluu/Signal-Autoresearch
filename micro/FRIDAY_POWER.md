# Conditional power diagnostic for the Friday wide-spread screen

Historical result stands. Before simulation fix morning indicators and valid quote masks, seed 916 and 512 shared uniform panels. Generate conditionally independent afternoon events at morning-wide odds multipliers 1, 3, 10 and 30. Calibrate an intercept per ETF to 29/800 marginal probability across all its eligible rows, including warmup. This synthetic calibration uses viewed data, never for forecasting.

Replay the complete original decision gate including 5000 fixed month-block draws. Require the independent vectorized implementation to reproduce historical scores and decisions. Report the distribution of passed screens and positive forecast gains against peers, Monte Carlo uncertainty and expected event counts. Below 80% passage indicates limited sensitivity under that specific alternative. Common shocks, shifting base rates and dependence beyond the observed predictors are absent. This cannot validate a trading rule or alter the registered rejection.

## Results

The pseudoinverse replay matched historical Brier scores, both gain estimates, half differences, bootstrap probabilities and decision to 1e-11. Two simulation runs agreed exactly. Each JSON interval contains the estimate followed by 95% Wilson endpoints.

| Conditional odds multiplier | Positive vs peers | Pass full screen |
|---|---:|---:|
| 1 | 20.1% | 0/512 |
| 3 | 72.7% | 8/512 |
| 10 | 99.4% | 142/512 |
| 30 | 100% | 296/512 |

Even the largest planted effect fell short of 80% power. The null passage upper endpoint was 0.75% under these simulated conditions. Weak power alone cannot explain the actual negative gain relative to peers, which was uncommon at 10x and 30x. Retain the failed forecast and classify modest persistence as unresolved. The design does not isolate rarity from small sample size or the combined gate. No threshold relaxation, reuse for tuning or order routing. For a future extension require prospective sensitivity checks and additional independent dates before confirmation.

Review 1917 suggested confirming SPY volume significance after excluding expiration weeks. The recorded SPY_COMPLEMENTS volume gains were -0.308% and +0.025%. There was no established significance to confirm. Decline that premise and avoid post-hoc calendar exclusions.
