# Late cash correction and calendar check

Preserve stock_reversal_repaired.json, stocks_v2.json and N.stock_pair.1 as
historical inputs. Reconcile the same 85 earlier ex-date events from STOCK_Q4.md
before rerunning January through September. No sign, horizon, membership,
feature, censoring or selection changes. Check all four reversal schedules,
the four stock rank screens and the momentum / proximity pairing. Verify
every old evaluation against archived metrics before applying corrections.
The primary ranking screens use the same baseline, mean lower rank correlation
at least .01 and positive halves. Preserve original pair criteria.

Before computing any fourth-quarter rankings, specify all four stock predictors
and their pair on the same 12 October-December decision dates as stock activity.
Report the conservative residual endpoints and both halves without pooling.
For the pair use identical criteria and compare against each component.
The quarter has already been seen for activity. Report as a sensitivity check
only. End-of-quarter distributions may remain incomplete. A separate sample
is required before confirmation. No strategy or funding decisions.

## Results

All four reversal materiality tests remained false. The main five-session
lower gap to momentum moved from -0.00972 to -0.00948. The corrected stock
ranking residual lower endpoints were +0.01920 for momentum, +0.01247 for
high proximity, -0.01877 for low beta and -0.01745 for low volatility.
Only the first two met the preexisting descriptive replication screen.

In Q4 their respective lower endpoints were -0.05092, -0.04440, -0.04954
and -0.03275. Each changed from positive in the first half of Q4 to negative
in the second. All four upper missing-rank endpoints were negative for the
quarter. These bounds account for unresolved ranks only, not sampling error
or missing cash records. Three time blocks are too few for reliable inference.
The pair failed complementarity in both periods. No promotion or inversion.

Run python micro/stock_cash_v2.py in the guarded paused slot with single-thread
BLAS and the pinned stock and Q4 caches. Two runs reproduced the corrected
aggregate. Independent least-squares residualization matched the existing
projection for the earlier period. The live routing report verifies the new
aggregate digest, retains original gains and shows Q4 evidence alongside
the existing historical tiers. The original database task and historical
registrations remain immutable. See stock_cash_v2_result.json for corrections.
