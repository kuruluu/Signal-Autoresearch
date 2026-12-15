# Incremental risk information from activity and extreme moves

New exploratory combination on previously used dates. Preserve original
STOCK_ACTIVITY and EXTREME_RISK decisions. No standalone retesting for
promotion. Use the extreme_forecast expanding sample, labels, controls,
30-day training delay, corrected cash, sectors and missing outcome bounds.
Test change in five-session absolute return percentile squared error.
Add two columns separately and jointly to the existing controls. M is
maximum daily return rank and C is the within-sector percentile of log
transaction count at t divided by its prior 20-session mean (take log
after dividing). No future order data or trade direction. Fixed model
with both columns, no interaction term or feature selection.

Require at least 1% conservative improvement of joint over baseline,
positive gain versus each single input, positive halves and positive
Q4 and 30-day-margin Q4 lower gains throughout. All three comparisons
must pass centered upper-tail four-date block tests with 5000 draws,
seed 881 and p times three <=.05 in development. Repeat M vs baseline
solely to verify original scores. Tests are exploratory and conditional
on previous research. Check scalar count features, model reconstruction,
and synthetic independent, redundant and complementary features.
Neither calendar extension nor a successful combination qualifies
for live use or rankings.

## Three-comparison review

Run attention_combination.py in the guarded single-thread research slot.
Both runs matched. The original MAX comparison reproduced to 1e-10.
Synthetic null, complementary and redundant predictors passed. All
comparisons use the same sector-dates and membership.

| Joint model versus | Observed development gain | Adjusted p | Q4 gain |
| --- | ---: | ---: | ---: |
| Controls | 0.2172% | .0678 | -0.0233% |
| Controls and MAX | -0.0186% | 1 | -0.0044% |
| Controls and count | 0.2334% | .0450 | -0.0191% |

The last comparison cleared the development significance check alone.
All three Q4 conservative ranges span zero. Count added no stable
increment to MAX. The joint model missed the 1% criterion and failed
transfer. Earlier Q4 exits give small positive observed gains but omit
four dates. Retire the combination for this risk target. No promotion.
Further combination work should prioritize distinct economic mechanisms
and direct comparisons with every component.
