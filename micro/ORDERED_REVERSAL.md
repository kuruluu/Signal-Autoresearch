# Ordered reversal frequency 01

Source DOI 10.1016/j.jfineco.2021.09.019, publisher excerpts. Test
a five-session US transfer, not the original monthly definition.
Use session_persistence rosters, 49 dates per year 2022/2023, same
252-session history and known corporate action checks. At 20:00 ET
count positive raw overnight gaps followed by negative same-day moves.
Score 10 times latest 21 count minus prior 210 count. Placebo reverses
order, negative previous trading day followed by positive overnight.
No dividend predictor. Prior structural breaks may distort raw signs.

Within each date and sector residualize each midrank against intercept
and ranks of 21-session return, volatility, overnight minus intraday
log return sum, and abnormal counts for each marginal sign (own lag
for placebo). Normalize residual or zero if degenerate. Predict positive
next-open through sixth-open total return rank. Bound missing returns
per stock_pair. Score main and paired difference from placebo, equal
sectors and dates. Require primary lower mean >=.02, difference >0,
positive halves, all single-sector omissions and 30-day mature subset,
one-sided centered four-date circular p times four <=.05 each year
and endpoint. Seed 819, 20000 draws. No trading or promotion.
