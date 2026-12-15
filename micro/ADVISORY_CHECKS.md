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
