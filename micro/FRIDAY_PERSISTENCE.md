# Morning to afternoon quote persistence

Exploratory registration on previously viewed 57 paired Friday months 2019-23. Morning inventory pressure could persist through afternoon in the same ETF. Predict full SIP spread above one cent at 15:55 from 09:35 ET, using frozen friday_quotes validity rules and hashes. Require at least six valid morning names. No price denominator, no order or fill claims.

Train on all prior pairs, freeze for both dates each month after 12 months. Compare pooled linear probability with fund intercepts, third Friday flag and other funds' morning wide fraction against adding own morning wide indicator. Ridge penalty 5 except fund intercepts, clip probabilities. Require lower Brier score also against each fund's historical rate. Equal names then dates then months. Require six matched names per date and both dates per month, 80% month coverage, 1% relative gain vs both, positive halves and median added slope, centered one-sided p <= .025 per comparison with 5000 circular three-month blocks seed 915. Report missing afternoon labels, no imputation. Check augmented least squares, planted and null controls and replay. No promotion without fresh confirmation.

## Disposition

Reject. The 44 complete paired months yielded Brier scores 0.032581 (fund history), 0.034282 (with calendar and peer conditions), 0.034788 (with own morning flag). Error rose 6.77% vs history and 1.47% vs peers. Both halves worsened despite a positive median coefficient 0.08977. The event was rare. Across individually eligible dates including the unmatched month, 29 of 800 matched observations exceeded one cent in the afternoon. No missing afternoon label among eligible morning names. These counts include dates usable for later training even if their month was excluded from scoring. Exact replay, pinned inputs, augmented least squares and synthetic checks passed. No portfolio changes.

## Worker review 1917

The first targeted activity retry matched its intended prompt and identified expiration week as a volume confounder, with an exclusion control. It omitted a rejection criterion and remains unresolved. The paired Friday test uses a third Friday indicator, which cannot isolate expiration effects. Do not relabel it as confirmation of the suggestion.
