# Intraday range and closing-price extremes

Freeze before scoring. Within each stock sector use the percentile of
mean squared log(high/low) over 21 sessions through t inclusive. A large
excursion can reverse before the close. This motivates a distinct risk
input. No directional prediction. Check finite positive ordered OHLC,
scalar reconstruction and invariance to rescaling. No price filtering
based on subsequent returns.

Use the identical chronology, labels and models in ATTENTION_COMBINATION
with range replacing transaction count. Preserve the earlier experiment.
Test range versus baseline, joint versus baseline and joint versus
each of range and maximum gain. Repeat MAX versus baseline solely as
a replay check. Require conservative lower gain >=1% versus baseline,
positive against individual components, both halves and Q4 positive,
including Q4 reporting lag subset. Apply the same four-date block test
with multiplicity factor four. Judge standalone range separately from
joint usefulness. Preserve absolute return rank as the prediction target.
Dates reused and Q4 outcomes previously viewed. No promotion.

## First screen and practical follow-up

Trailing range cleared the exploratory comparison versus controls with
lower reductions 1.108% development, 1.219% Q4 and 1.022% early Q4.
Adjusted p .0032. The joint model failed versus range alone. Do not
retain MAX. Replayed twice and earlier count results reproduced.

Freeze a separate diagnostic. Same expanding fits, minimum 12 dates and
30-day training delay. In each sector flag floor(n/5) highest predicted
absolute-return ranks. Count fraction of flags followed by absolute
five-session total moves >=5%, and also report base rate. Compare
range-augmented model with controls and with direct sort on range.
Use alphabetical ties. Unknown labels contribute [0,1] by sign of
difference in selection weights, preserving common flags. Equal sectors
then dates. Require lower precision gain >=1 percentage point in
development, positive halves, positive Q4 and lag subset, four-date
circular block centered p times two <=.05 with seed 883 and 5000 draws.
Separate practical diagnostic on reused data. No change to original
error metric or trading recommendation.

## Three-part review

Equal-number alerts for absolute moves of 5% or more yielded these
equal-sector percentages. All flagged outcomes were observed.

| Sample | Controls | Range alone | Controls plus range |
| --- | ---: | ---: | ---: |
| Development | 23.19 | 25.50 | 24.46 |
| Q4 | 28.22 | 28.71 | 29.26 |
| Earlier Q4 | 26.02 | 27.20 | 27.78 |

The augmented model beat controls by 1.26 percentage points in
development (adjusted p .0184), but lost 1.04 points to direct range.
Both Q4 comparisons were positive. The three findings are distinct.
Range helps forecast rank. MAX fails to complement range. The fitted
alert does not consistently beat the simpler range ordering. Keep
range as an exploratory magnitude indicator only. The sample has 20
development dates and 12 reused Q4 dates. No direction or profit claim.

Run attention_combination.py, range_risk.py and range_alert.py in the
guarded slot. Replays agreed. The shared combination code uses the
internal column name count for the alternate input, replaced by range
in this experiment. range_followup.py registers six advisory reviews.
