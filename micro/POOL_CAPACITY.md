# Joint ETF design capacity

Reuse only the 170 historical development observations, after exact replay.
Model future preselected sector and style comparisons using centered paired
gain residuals and original baseline rank correlations sampled together.
Lengths 170, 248, 340, 425, 510, 680 weekly observations. 248 includes
training and is only an optimistic calendar bound. Larger lengths are
simulated, never additional empirical evidence. Shift both gains by
.01, .015 or .02. Retain .01 observed magnitude floor for each.
Test one-sided maximum of two standardized means, 5% global null.
Use 20000 calibration and 20000 evaluation draws with identical circular
block scheme as pool_power, lengths 4,8,16 and seeds 6201/6202.
Measure joint significance alone and including magnitude and both halves
positive for full and incremental forecasts. Require 80% across block
lengths for design planning. Assume stationary historical noise. No
historical reclassification, portfolio test, or changes to worker gates.
