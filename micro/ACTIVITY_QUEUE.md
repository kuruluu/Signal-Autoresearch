# Activity queue v2

Read alongside MICRO_SIGNAL_RESEARCH_PLAN.md and MICRO_SIGNAL_IMPLEMENTATION_PROMPT.txt.
The independent worker calls activity_queue.refill from register only after all
pending jobs drain. It inserts at most three registered tasks per transaction.
Existing review, watchdog, resource and retry rules remain in force.

## Scope and provenance

The source is the twelve completed D.activity_wave1 proposals and their original
six Python definitions. The two suggestions for each definition share one experiment.
They are advisory. Text never becomes code. Require both sources, all four fields,
the original measured gain and the canonical definition. Record clock, target and
volume issues, then use the registered rules regardless of model wording. Preserve
originals, hashes of parent records, input pins, code digests and the evaluation contract.
No claim of semantic validation of arbitrary prose. Only this family is supported.

1. Reproduce six existing magnitude forecasts with new funded sizing comparisons.
2. For each successful comparison ask Nemotron for a mechanism and falsifier with
   one allowed modifier or an explicit abstention. No sorting on favorable results.
3. For each choice, register a new test including the original activity feature and
   modifier main effects on both sides. Abstention ends the branch. No new degrees
   of freedom from model text. A distinct operator family needs a reviewed version.
4. After exhaustion the worker waits for new eligible inputs. Failed IDs retain
   bounded retry history. No loops that generate copies to keep the machine busy.

## Economic and statistical controls

Use the ACTIVITY.md schedule and wave 1 controls. Information cutoff 20:00 ET.
Absolute dividend-inclusive returns from t+1 open to t+6 open. Omit the last
training decision before every refit. Compare ridge normal equations to an
augmented least squares implementation. Compare relative squared error changes
with paired circular eight-date blocks, 5000 resamples and a descriptive
one-sided correction for up to 12 executed comparisons. Adaptive modifier selection
and earlier use of these dates prevent treating these as confirmatory tests.

For each side, give the lowest predicted magnitude the highest portfolio weight,
floor negative magnitude forecasts at zero and use the same buffered rank policy.
Both books target full investment before the buffer, rounding, cash and execution
constraints. A realized idle cash difference exceeding one percentage point is
flagged. This is approximate exposure matching. Compare separate $10,000 books
with the same 15 bp per side, strict buy limits, opening prices, T+2 proceeds and
dividend handling. No use of forecasts as price direction. A market-wide additive
term may leave order ranks unchanged. Each simulation must reconcile its ledger.
No ranking promotion, broker access or sealed observations. Independent replication
remains blocked until an eligible separate universe is registered.

## Checks

Use python micro/check_activity_queue.py in the guarded paused slot with single
thread BLAS. It uses an isolated database, temporary histories, synthetic controls
and one real replay. Use python micro/activity_report.py while running to verify
completed local books against their CSV exports. For registered task packets,
inspect the local tasks table under N.activity2. Worker progress is recorded in
micro/state/RESEARCH_PROGRESS.txt. Keep raw results and histories local.

## Market-wide breadth attribution

Post hoc audit on the same dates. Run python micro/breadth_audit.py under the
guarded paused slot. The forecast is linear before the zero floor. Remove the
centered breadth term from the full model, retaining the jointly fitted remaining
coefficients, and separately add that term to the reference forecasts. The
shared shift leaves uncapped ranks unchanged by construction. Check actual orders
because the floor could still create ties.

Two identical runs verified the original funded results. With either coefficient
set, adding the common shift made no order changes at either cost. Refitting the
other coefficients changed capped ranks on 131 of 170 dates. Trial minus control
ending equity was -$271.38 at zero cost and +$316.24 at 15 bp per side. The latter
included $233.40 lower modeled fees on 58.27% lower turnover. Cash available for
future whole-share trades depends on costs, so the two simulations have different
paths. Do not interpret the difference between cost scenarios as fees alone.
The trial held 1.54 percentage points less idle cash. No evidence here that
the contemporaneous breadth level directly improved ETF selection. Investigate
a direct turnover control before attributing the gain to forecasting.

The read-only report flags directional or unclear magnitude claims in model
rationales for human review. This is keyword triage. In particular, the first
burst proposal described price continuation. Treat its numerical interaction as
exploratory only. It cannot validate that directional narrative.
