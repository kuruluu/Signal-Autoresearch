# Calendar volume independent computation

Run calendar_volume_audit.py in the guarded idle slot. The script verifies the six registered packets in the local database. It computes target dates by independent weekday arithmetic, builds scalar feature windows, residualizes each calendar flag against the baseline controls, and uses bootstrap multiplicities instead of indexed loss matrices. All metrics agreed with calendar_volume.evaluate to 1e-10 absolute tolerance. Both runs matched. This validates computations on shared inputs, not economic generalization. Worker interpretations remain a separate readout.

Both panels used 487 training and 725 evaluation dates, with 46 unmatched nominal weekday targets across both periods per panel. No substitutions. Percent reductions in squared error follow.

| Panel | Rule | Overall | Event | Adjusted p |
|---|---|---:|---:|---:|
| Sector | First weekday | 0.066 | 12.17 | 1 |
| Sector | Last weekday | 0.365 | 12.29 | 1 |
| Sector | Third Friday | 0.663 | 12.88 | .05159 |
| Style | First weekday | 0.156 | 6.04 | 1 |
| Style | Last weekday | -0.046 | 4.75 | 1 |
| Style | Third Friday | 0.055 | 0.61 | .01200 |

None passed. Sector third Friday is a near miss on the statistical threshold, with overall gain declining from 1.089% to 0.083% between halves. The style result cleared significance but missed the 0.5% overall gain requirement. Only 35 third Fridays were scored per panel. Preserve the thresholds, signs and search history. Event-only improvements cannot substitute for the primary outcome. No trading or independent validation claim.

## Worker completion

All six N.calvol1 tasks finished. Every metrics dictionary matched the independent audit result exactly. All six threshold decisions and quoted numerical comparisons were correct. Only sector third Friday cleared the single 0.005 MSE threshold. Python retained the complete statistical gates and no model passed them.
