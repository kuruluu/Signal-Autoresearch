# Downside variance share

Exploratory follow-up to TAIL_CAL on viewed SPY history. Same dates,
labels, split, bootstrap and gates. Train from index 20 every fifth
session excluding 2016 straddles, score from 505. Only labels ending
through decision open. Ridge linear probability (penalty 10, free
intercept, clipped to [0,1]). Base predictors are log daily SD relative
to 1%, trailing sum divided by SD times sqrt(20) in denominator,
and fixed Student probability times ten. Add twice the negative share
of squared returns minus one. All features use 20 open-to-open daily
total returns. Compare expanded against base and fixed Student.
Require both Brier gains >=1%, both halves positive, adjusted p<=.05
in each era. Check planted vs null, label timing and replay via
augmented least squares. No trading, no promotion.
