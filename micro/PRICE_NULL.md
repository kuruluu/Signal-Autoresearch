# Price-level forecast controls

Ghorbani and Chong (2020), https://doi.org/10.1371/journal.pone.0230124,
local source 29 pp. 8-11. The paper describes overlapping price windows,
scaling to a reference price, centering, exponential weighting and
ten forward prices. It compares reduced dimension estimates with
Gauss-Bayes and moving averages. A one-session shift between windows
does not by itself establish leakage. Exact timing of fit and model
selection needs verification before replication.

Freeze an independent diagnostic under a Gaussian additive walk with
unit innovation variance. Compare last price versus flat trailing
10- and 50-price means on day 10 and summed across horizons 1-10.
Use 2000 consecutive origins for the analytic variance of average
last-price squared error at day 10. Verify using independent block
matrix weights and 100 paths seed 819. This is a benchmark audit
only, no claim to implement the authors' estimator. Future forecasts
must beat persistence for level error and an expanding drift forecast
for returns, use only reference prices known at decision, fit all
transforms inside training, and purge unmatured targets.
