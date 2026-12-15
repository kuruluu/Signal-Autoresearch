# Automatic advisory checks

Two bounded design families are covered, D.maximum1 and D.range1.
The parent question remains fixed. The local model receives the target
and a request for an explicit rejection rule. Existing stored requests
and results are preserved. The first worker startup after installation
reviews completed designs. Each new design is checked in the same
database transaction as completion. Results are stored locally in
advisory_checks_v1 with an evidence digest. Repeated checks never
overwrite the first review.

A lexical mismatch or missing rejection rule triggers one clarification
in the existing worker queue, using D.maximum_review1 or D.range_review1.
An unresolved clarification receives no further automatic attempt.
No lexical check can establish statistical validity. Manual review
remains necessary even when all cues are present. A completed task
represents worker throughput and does not imply an accepted proposal.
The checks do not generate executable model code or trading instructions.

Run check_advisory_checks.py with the local database present. Its
in-memory queue checks the original off-target response, all twelve
bounded routes, one clarification limit, unrelated tasks and rejection
of changed evidence. The live startup flagged the original asymmetry
response for a directional target, missing comparison and missing
rejection rule. Its existing clarification was retained.

## ETF variance, SPY complements and implied slope

The generic design instruction elicited unrelated predictors for explicit diagnostic questions. Route these twelve questions by registered ID and apply topic checks to hypothesis and control together. Require rejection language in control. A match only goes to manual review. Keyword checks cannot verify a mathematical identity, causal explanation or timing. Do not promote replies to trading evidence.

At reload the backfill flagged all three original variance replies and two SPY complement replies (activity and down). Preserve the originals and allow one targeted retry each. The remaining seven primary questions use targeted prompts from their first attempt. Recheck actual wire hashes before attributing a change in relevance to prompt wording. Run python micro/check_advisory_checks.py with the original local task archive for regression tests.

Run python micro/verify_advisories.py to audit a consistent read-only snapshot. Missing retries are expected for pending or unflagged primary tasks. All five initial flagged calls matched the reconstructed generic message and result hashes. The verifier labels them legacy_generic, always unresolved. It checks the latest recorded call and the registered parent of targeted retries. Matching fingerprints establish the message and result pair recorded by lab.py, not answer correctness.

## Review of D.variance_review1.common

The matched response expanded squared errors as the centered sums of squares of outcomes and forecasts minus twice their centered cross product. This omits n times squared mean error and sums over time instead of funds within a date. With nine unit outcomes and nine zero forecasts its right side is zero while squared errors sum to nine. The existing sector_attribution.components constant-error control catches exactly this case. Keep the reply unresolved and use the tested per-date identity MSE = squared mean error + population variance of errors.
