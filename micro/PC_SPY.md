# SPY principal-component transfer 01

Use PC_FORECAST.md specification unchanged on the pinned 1993-2023
month_history SPY archive, previously viewed. Every tenth session
from index 420 while t+11 exists, forecast at 20:00 ET. Exclude
windows straddling 2016. Require 400 earlier and 180 later origins.
Verify every forecast via SVD, all transforms using data through t.
A. Compare ten-day closing price change divided by decision close with
zero, expanding mean of all mature ten-day simple close returns and
trailing 10 and 50 mean prices relative to close. Also report raw
level MSE. B. Apply identical forecast to t+1 to t+11 open total
returns including dividend entitlements. Compare to zero and expanding
mean open total return with outcomes through t-1 only. No rescaling.
For each target require >=1% relative MSE gain against both primary
baselines in each era and positive gains in each half. Later one-sided
centered circular bootstrap, eight origins, 20000 draws seed 819,
Bonferroni times four <= .05. Moving averages diagnostic only.
No costs, fills, admission or optimization. This is a forecast test.
