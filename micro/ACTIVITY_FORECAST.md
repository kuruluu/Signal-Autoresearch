# Next-session trading activity

Freeze before inspecting new outcomes. The question comes from the
activity work and pending liquidity advisory. A high trade count given
share volume may indicate persistent participation. Test both whether
counts help predict next-session volume and whether volume helps
predict next-session counts. No inference about spread, fills or returns.

Use range_downside stock-date and sector membership across the two
static historical rosters separately. At 20:00 ET on each of 49 dates
predict the sector percentile of next-session share volume (or count)
divided by its trailing 20-session mean through t. Mark missing or
unusable next-session observations and structural actions unknown.
Compare expanding OLS with intercept and within-sector percentile ranks
of today's absolute close return, 21-interval close volatility, today's
log high/low, prior 20 mean dollar volume and three own-series features.
Own features are current level relative to previous 20 mean, last five
mean through today relative to preceding 15 mean and coefficient of
variation of previous 20 levels. Add the three other-series features.
Check all counts, volumes and price ranges. No use of subsequent prices
or future activity in the predictors.

Use 12 completed prior dates minimum, equal weight per sector-date,
observed training ranks, paired squared-error bounds from extreme_forecast,
37 test dates per year. Require conservative relative error reduction
>=1%, positive halves, positive under all scoring-sector omissions,
centered upper p times four <=.05 using circular four-date blocks,
5000 draws seed 893. Each direction must pass both years. Reproduce
stock membership and test synthetic predictable and irrelevant features.
Already viewed data. No promotion.

## Result and decision

Exact replay matched both annual panels and the synthetic controls passed.
Adding counts reduced volume-rank mean squared error by 0.851% in 2022
and 0.831% in 2023. Adding share volume reduced count-rank error by
0.664% and 0.761%. All halves and scoring-sector omissions were positive.
The adjusted block p was 0.00080 in each case, at the simulation floor
for these four comparisons only. This does not account for prior research.
Bounds normalize paired loss differences by observed baseline error.
They cover held-out label uncertainty conditional on the fitted models.

Neither direction reached 1% in either year. Retain as weak descriptive
evidence for activity persistence. Do not promote, tune the threshold,
or infer cheaper execution or a directional return. A separate execution
study needs direct spread or fill outcomes at realistic order times.
