# Sector liquidity and delayed information

[Hou (2007)](https://academic.oup.com/rfs/article-abstract/20/4/1113/1615954)
motivates a directional lead-lag test. The pinned US stock cohort provides
sector and traded dollar volume. Neither is a substitute for exact industry
or capitalization in a paper replication. This new transfer asks whether
more heavily traded stocks anticipate moves among less traded peers.

Freeze stock_reversal.inputs(True), static December 2022 membership,
37 decisions every five sessions from 2023-01-03 through available
September 2023 data. At 20:00 ET t, within sector sort by mean dollar
volume t-25 through t-6, breaking ties alphabetically. Exclude known
structural events from t-25 through t. Compare top and bottom thirds
(floor, minimum three each). Signal is group median close t / close
t-5 minus one. No cash adjustment for formation due to posting uncertainty.
Outcomes are group median repaired total returns from t+1 to t+6 open.

Use all 55 sector pairs per date. For each, sign of leader signal
difference times sign of follower outcome difference, ties zero. Compare
mean concordance against zero, against follower own momentum forecasting
same outcome, and against reversed group roles. Propagate unknown median
endpoints using minus/plus infinity, then worst attainable pair signs.
Bound the shared-outcome contrast jointly. Conservative independent
bounds for reversal. Require mean lower bound >=.02, positive halves,
positive after removing any sector and centered one-sided p times three
<=.05 using 5000 circular four-date blocks seed 877. Dates are units.
Verify synthetic leadership and missing-return controls, no overlapping
group members, and exact rank comparison when complete. Exploratory only.

## Development and frozen extension

The 37 dates had 11,991 observed stock outcomes and 11 unknown.
Lower concordance .05946 (adjusted p .107), gain over own .03440
(p .572), over reverse .07076 (p .060). All three remained positive
in both halves and all sector omissions but failed corrected inference.
Preserve the reversal comparison as a near miss. Before Q4 scoring,
freeze identical tests and thresholds using stock_q4.extension, beginning
October 2 2023 every fifth date with complete labels. Reproduce prior
scores from extended inputs first. Report Q4 separately. Already viewed
for stock activity, very few blocks, no independent confirmation.

Before Q4 outcomes, replay stopped on a prior-score mismatch. The pinned
stock_q4_result.json reports 85 late cash events with earlier ex-dates.
Verify that removing only these extra prior cash records recovers the
original scores exactly. Retain a separate corrected prior sensitivity.
Stop if this fails. Report Q4 cash reporting lag sensitivity on exits at
least 30 calendar days before December 29, matching stock_q4.py.

## Extension and methodology review

Run leader_diffusion.py then repeat with --q4. Restoring earlier cash
data alone reproduced original scores. With all 85 late records, lower
gain over own fell to .03243 and the reverse contrast remained a miss
(p .0576). The 12 Q4 dates included 3,855 observed stock outcomes and
one unresolved. Leader concordance .03030, gain over own -.06364,
over reverse at most -.03939. Restricting to the first eight dates
for cash posting lag also left both comparisons negative. The two
extension runs matched. No pooling, trading or promotion.

Across the development, cash revision and time transfer checks, retain
this failure. Require subsequent stock label audits to distinguish data
vintages and check lag sensitivity. The three-block Q4 evaluation is
small. No claim about the original industry and capitalization effect.
