# From variance to five-session loss probability

Freeze before inspecting loss scores. Use both SPY_RANGE_AUDIT strong
forecasts, baseline and range, with identical smearing. At each 20:00 ET
decision estimate probability of losing at least 2% from t+1 open to
t+6 open including dividends. For each model divide past five-session
total returns by sqrt(5 times their original forecast daily variance).
Use the empirical fraction below or equal to -0.02 divided by today's
forecast scale, with half-count smoothing (hits + 0.5)/(n+1).
Use only prior predictions with exit strictly before decision and at
least 104 such observations. Retain earlier history for later training.
No fitted threshold, distributional assumption or trading direction.

Compare paired Brier score reduction to baseline, and to trailing
expanding event incidence with identical smoothing. Require at least
1% relative improvement vs baseline, both halves positive, positive
vs incidence, positive excluding each year, centered upper p times two
<=.05 for range versus baseline in both periods. Circular eight-decision
blocks, 5000 draws seed 904. Report calibration in the high-risk state
(predicted probability >=10%) and descriptive contributions when both
allocation rules were capped. Verify scalar probability, known synthetic
tails and future invariance. Reproduce parent. Viewed data only. No trades.

## Outcome

Reject general transfer. Brier scores in order baseline, range and
historical incidence were 0.12789, 0.12800, 0.13227 earlier (145/931
events) and 0.09599, 0.09462, 0.10070 later (45/401 events).
Relative improvement -0.084% earlier and +1.420% later. Adjusted
p 1.0 and 0.00040 respectively, the latter at simulation resolution.
Of the later improvement, about 64% came from the 224 dates where
both inverse-volatility weights were capped. Earlier capped dates
contributed negatively. Among later range warnings the mean forecast
was 17.35% against 16.36% observed across 214 decisions.

Controls, parent reconciliation and exact replay passed. Period-specific
performance does not establish stability, especially given the small
later event count and prior search. No recalibration, threshold search
or order. Preserve the original variance forecast for distinct tests.
