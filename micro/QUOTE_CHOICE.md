# Does quote activity improve cross-stock cost comparisons?

The 2022 and 2023 matched samples are viewed. The within-stock forecast
failed both years. Do not use this result for market timing. Test a separate
exploratory hypothesis on the same panels before requesting fresh data.

For each year separately, fit Jan-Jun ordinary least squares log half-spread
on intercept, log prior midpoint and log prior half-spread, then add log(1+
updates). Also evaluate both models with each stock's training mean log
outcome as an extra predictor. Use leave-one-out means for training rows
and full training means at test. Limit all fits and comparisons to stocks
with at least two complete training observations. Use the frozen matched
payer and first peer as the only choices on each Jul-Dec decision.
For each model choose the lower forecast, breaking ties alphabetically.
Record choices before looking up outcomes. No assumption that securities
are interchangeable investments. No fills, trades, or allocation changes.

Report test pair and date counts, switch frequency, usable quote rates by
policy across eligible choices, and equal-date mean half-spread bp saved
by adding updates. Include unchanged choices with zero difference. Score
switched choices only if both outcomes valid. Also report sensitivity
assigning every unobserved switched difference -10 bp. Cluster repeated
stocks within date by averaging pair differences before inference.
Use centered circular ten-date bootstrap 5000 draws seed 935, Bonferroni
four across two comparisons and two years. Require >=70 scored dates,
>=80% complete switches, positive Q3 and Q4 savings, adjusted p <=.05,
>=0.1 bp savings and positive sensitivity in both years for the historical
mean comparison before pursuing an independent test. These are quote
proxies. Do not infer execution quality or profitability from them.
