# Advisory replay and missing outcome review

The worker records SHA-256 fingerprints for each successfully parsed D.
response and its final user message after context truncation. This begins
with the December 15 worker reload. No historical hashes are inferred.
Run python micro/verify_advisories.py to compare the last response with
the stored task and the current full repair prompt for three maximum
return diagnostics. A compacted message or subsequent prompt revision
can differ. The digest does not authenticate the server, model weights,
or schema. Matching only permits manual review.

The censoring retry finished before the reload. It referred to confidence
bounds without specifying what to assign missing outcomes. Preserve this
failed proposal and use the deterministic identification bounds already
implemented in extreme_forecast.intervals.

For n stocks with k missing outcomes, an observed midrank percentile p
in the available subsample has full-panel bounds p*(n-k)/n through
p*(n-k)/n + k/n. Give missing names the conservative interval [0,1].
The difference of two squared errors is affine in the outcome, so its
minimum and maximum occur at endpoints for fixed predictions. Summing
individual extrema gives conservative bounds because simultaneous ranks
must also respect ordering. This does not bound model retraining on
missing responses or account for universe selection.

Run python micro/check_missing_ranks.py in a guarded idle slot. A scalar
comparison implementation checked 1,755 completions of three fixtures,
with zero to three missing labels each and eight discrete fill values.
All ranks and paired losses fell inside the intervals. Complete panels
collapsed to the exact loss difference. No new empirical signal follows
from this implementation check.

The first tracked downside retry matched the revised prompt and stored
response. It correctly named the horizon and controls but supplied no
rejection criterion. Retain as unresolved. Do not enqueue another retry.
