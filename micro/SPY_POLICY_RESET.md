# Post-meeting SPY risk diagnostic

Pre-score exploratory registration on previously viewed outcomes. Use P126 pinned calendar metadata only. Test whether uncertainty resolves after a scheduled policy meeting, so the observed price range overstates subsequent risk. Distinct from even-week return timing. Use held scheduled dates only from 1994-2023 and omit the cancelled March 2020 date. At 20:00 ET flag a meeting ending on the decision date or four preceding SPY sessions. Do not infer future meeting dates, policy direction or exact statement times.

Use spy_range_audit phase zero, strong eight-feature baseline, expanding OLS and the same strict maturity cutoff. Evaluate next-to-sixth open log variance. Start both models after 104 mature windows with decisions from 1994 onward and require both indicator states in training. Split at 2016 and skip crossing forecasts. Require median negative added slope, >=1% incremental MSE gain, positive QLIKE reduction and centered circular eight-window p <=.025 in each era, 5000 draws seed 924. Report flagged counts and gain on flagged dates. Check calendar hashes, synthetic timing boundaries, exact baseline alignment and QR. No modifications to frozen range protocol.

## Disposition

Reject. Across 1001 early and 401 later forecasts, overall MSE increased 0.081% and 0.237%. QLIKE also worsened. Despite negative coefficients in both periods, the flagged-date gain reversed from +1.811% on 160 windows to -0.801% on 63 windows. No calendar override. QR, timing boundaries and both replays matched. The baseline uses the same aligned post-1993 training rows as the augmented fit, not the frozen model coefficients.

Source note: an independent request for the SEC 2023 Q1 filing index returned HTTP 403. No filing observations were scored or substituted for meeting dates.
