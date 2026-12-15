# Can low range identify safer stocks than low volatility?

Freeze before scoring. Paired risk classification on two previously viewed
historical rosters. Use all 49 five-session decisions per year from
range_2022_panel and corrected stock_vintage (Jan 3 and Oct 2 grids).
Same liquidity, corporate action and age screens as RANGE_2022 and
MAXIMUM_RETURN. At 20:00 ET rank the lowest fifth, floor within each
sector, alphabetical ties. Compare 21-day average squared log high/low
to population volatility of 21 close returns. No portfolio allocation.
Classifications compare individual stock outcomes from t+1 to t+6 open.

Primary event is a loss >=5%. Secondary is loss magnitude clipped to
[0,10%] to bound unknown labels. Report separately actual positive
events >=5%, overlap and changes in membership. Compare low volatility
minus low range with shared labels canceled. Bound missing observations
at the endpoint extremes. Give equal weight to sectors then dates.
Use 5000 circular four-date block draws seed 887 and centered one-sided
p times four for two years and two loss endpoints. Require a 0.25
percentage point lower event frequency or five basis points less
mean clipped loss respectively, positive halves, positive after every
sector omission and positive with exits at least 30 days before year
end. Require each endpoint to pass both years for a reproducible claim.
No inferred CAGR or net savings. No orders.

## Risk results and follow-up registration

Across 49 dates per year the low-range subset reduced large losses by
at least .210 pp in 2022 and .507 pp in 2023. Only 2023 passed. Lower
clipped loss improvements 3.67 and 3.64 bp both missed. Large gains
also declined by at least .501 and .381 pp, respectively. Selection
overlap was 67% in both years. This is no directional advantage.

New descriptive finding: range changed fewer names. Freeze follow-up
using the same stock sets. Add a slower 63-interval close volatility
benchmark. Exclude known structural events over 63 intervals for all
rules to keep membership matched. Use half the sum of absolute changes
in equal-name weights per sector as one-way target turnover. This
excludes price drift. Test volatility minus range for 21 and 63 interval
comparators in each year using the same four-date circular bootstrap,
seed 888, 5000 draws, p times four. Require at least 2 pp lower turnover,
positive halves and all sector omissions. Report the corresponding 5%
up and down event changes with bounds. Include a constant risk rule
with identical inputs on both sides as a negative control. This is
classification stability, not realized account turnover or fee savings.

## Stability and three-endpoint review

Both scripts reproduced exactly. Run range_downside.py and
range_stability.py in the single guarded worker slot. For the first,
bounds list volatility, range and their difference. For the second,
turnover lists range, 21-day and 63-day volatility. Comparisons are
volatility minus range, in ascending horizon order. Outcome arrays
show loss event, clipped loss and upside event within each bound.

Mean one-way target turnover in 2022 was 21.18%, 27.96% and 13.16%.
In 2023 it was 22.80%, 30.12% and 13.14%. Range improved over 21 days
in both periods, adjusted p .0008 each, and lost to 63 days in both.
No stable large-loss reduction over the slower rule. Unchanged inputs
gave zero turnover and the independent membership formula matched.

Across tail frequency, clipped magnitude and stability there is no
reproducible advantage over both comparators. Do not assume cost savings
from the same-window result. Retain range for movement forecasts only.
These are rankings of individual outcomes, not funded backtests.
