# Matched rank screen power

Diagnostic on viewed BASELINE_PANEL lower bound sector scores. Center
each factor-year by its grand mean, then shift by common effect on
lower-bound rank association. Resample whole dates in circular blocks
of four independently by year, paired across sectors and factors.
1000 synthetic year pairs, seed 771. Keep real mature-position mask.
Apply original inner 20000 bootstrap indices (seed 819) and all gates.
At most 82 hits qualify after 12 tests, so use 83rd largest centered
resample mean as critical value. Verify by direct counting. Compare
detection at 0, .01, .02, .04, .06, .08, .10 and 80% joint threshold.
Also report sign consistency alone and non-bootstrap gates at .02.
This location-shift simulation is conditional on two short empirical
noise histories. It neither generates security paths nor proves power
in new regimes. Do not change existing decisions.
