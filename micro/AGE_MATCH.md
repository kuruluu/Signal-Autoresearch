# Matched quote age diagnostic

Viewed ADJACENT_QUOTE. Freeze before obtaining additional quotes.
Exclude first formation (prior outside year), keep original split.
Collect historical 09:35 snapshots on outcome minus five sessions.
Require valid old, recent and outcome quotes on identical rows.
Compare quote-only and daily enhanced forecasts trained separately
by age. Reuse ADJACENT_SCORE transforms, target and equal-date MAE.
Primary hypothesis daily features reduce absolute error by more bp
using old quotes. Also test quote-only improvement from using recent
quotes. Require positive paired mean, halves and after removing three
best dates, 22 test dates, one-sided centered circular four-date
bootstrap 20000 draws seed 935 adjusted twice at .05. Describe
eligibility losses. No trading or attribution beyond matched sample.
