# Conditional design sensitivity

Freeze before analysis. Use the exact 170 x 44 paired gain matrix from
the previous forecast replay. Estimate significance-only sensitivity
to a constant +.01 shift of each pooled statistic. This stylized shift
acts on the mean statistic and is not a simulated viable trading rule.
Center each column. Use common eight-week circular blocks, 20,000
calibration draws seed 6201, independent 20,000 evaluation draws seed
6202. Compare marginal testing, the registered maximum of 44 raw means,
a maximum of 44 means scaled by frozen bootstrap standard errors, and
a hypothetical future family restricted to the two pooled forecasts.
Require nominal global-null family rejection <=6% in simulation. Report
joint and separate detection rates, 80% detectable shifts and null
rejection. Repeat at 4 and 16 weeks for dependence sensitivity. Preserve
all existing decisions. These rates omit the additional economic and
stability gates, and condition on estimated residuals and fixed forecasts.
Do not treat any new rule as preselected for historical inference.
