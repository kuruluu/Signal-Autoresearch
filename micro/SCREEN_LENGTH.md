# Screening sensitivity and sample length

Diagnostic only. Retain original panel and all decisions. For each
factor and year center the 49 lower bound daily scores. Simulate
independent years alternating these two templates, resampling all six
series together in circular date blocks. Compare 2,4,8,16,32 years
(49 decisions each). Independent seeds 1911 calibration and 3921
evaluation, 5000 paths per stage. For each horizon use calibration
SD of pooled means by factor at block 4. Freeze the largest 97.5th
percentile of maximum standardized means over blocks 4,8,12.
Require positive half means and exceeding this critical value.
Check any-factor null false alarms (Wilson 95% upper <=5% for
each block scenario), power for .02 location shift, with and without
a pooled .02 point estimate floor. Also simulate .04 with floor.
No forecast admission or claim of independent market validation.
Absolute power is conditional on repeating these noise regimes.
