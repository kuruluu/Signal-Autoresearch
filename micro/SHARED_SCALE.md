# Shared volatility control

Post-view method diagnostic only. Use 10,000 paired paths of 200
observations, seed 819. Independent normal innovations for forecasts
and outcomes, either constant scale or common sixfold scale for
ten observations (a stress scenario, no fitted parameters). Repeat
with planted conditional correlation +0.30 and -0.30. Compare Pearson
correlation, balanced sign accuracy, and correlation after removing
the known high-scale window. Count correlations as negative as the
late PC result with balanced accuracy within .03 of half. Verify that
positive scaling preserves signs and oracle rescaling restores the
baseline. No empirical significance, reversal trade or admission.
