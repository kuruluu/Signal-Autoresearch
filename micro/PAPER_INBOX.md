# Private full-paper reader

The existing Windows worker calls paper_reader.run_one when its registered
queue is empty. There is no second model process or server port. The
existing four inference threads, one slot, CPU duty limits, model tests,
temperature shutdown, recovery and mode controls apply. Codex need not
stay active. The computer must remain awake and telemetry must be current.

## Local intake

Place a completed PDF named ssrn-2128127.pdf (replace the number) in
micro/state/papers/inbox. The reader checks for new names between jobs.
Use only research copies you are entitled to process. No SSRN queries,
session export, browser automation or password storage. Title lookup
uses research/papers.csv and frozen wave cards first, then Crossref
metadata via the public DOI. The default license field records unverified
rights. Match alternate versions explicitly. For a different edition, supply
an adjacent same-stem JSON with title, doi of actual edition, url, license,
sha256, ssrn, prior, authors and retrieved UTC. A local document and
verified bibliographic record do not imply rights to redistribute.

Other PDFs with metadata can be indexed manually using paper_inbox.py
--scan when the worker is paused. Correct rejected inputs before rescanning.
Duplicate content, normalized title, or DOI does not create an independent
study. Existing filenames are immutable. Use a new versioned filename
and a separate reviewed migration if replacing a document.
Files must be text PDFs with matching title and 2 to 180 pages below 20 MB.
The conservative year filter quarantines even incidental references to
sealed years. The parser has no OCR or chart interpretation. Short pages,
tables, mathematical notation and misordered columns need visual checking.

## Local state and verification

Use the existing Python runtime from micro/run.ps1. Run
python micro/paper_report.py to refresh micro/state/papers/progress.json.
The private reading.db contains exact page spans, grouped notes and
child ids. The separate lab.db calls and usage_log record PDF job times
and CPU. All source documents and model text stay in ignored state.
Only identifiers, checksums, code and aggregate progress belong in Git.

Preview uses selected sentences across a document, cannot establish full
coverage and is never a replication. The exhaustive path partitions all
normalized extracted text into bounded packets, provides numbered choices
and attaches the selected source span deterministically. Each call processes
one packet. Recursive groups of up to six produce a brief with hypothesis,
timing, comparator and missing data. The citation shows which sentence
the model selected. It does not prove the summary is correct. All
claims remain advisory, require independent checking and cannot trigger
execution or trading. Each three successful packets create an audit record.
Repeated findings are flagged for review. Three failed attempts leave a
gap and prevent that document from silently completing. Other jobs continue.
An interrupted inference remains unfinished for replay after recovery.

Run check_paper_reader.py for interruption and dependency tests.
check_paper_corpus.py uses an isolated synthetic responder with actual
local packets. It verifies structure only. The real reader never imports
the responder. Verify live results using paper_report.py, which checks
the file hashes, evidence anchors, and the full brief dependency tree.

## Historical follow-up

* P35, Kevin Pan and Yao Zeng, ETF Arbitrage Under Liquidity Mismatch.
  [ESRB Working Paper 59](https://www.esrb.europa.eu/pub/pdf/wp/esrb.wp59.en.pdf)
  December 2017. Same authors and title as the SSRN candidate. Edition
  differences remain possible. Page 5 describes confidential participant
  lists, dealer identifiers in TRACE and daily creation/redemption baskets.
  Method text recovered. Exact replication remains input blocked.
* P22, [Aalto journal copy](https://acris.aalto.fi/ws/portalfiles/portal/82241975/Short_term_reversals_returns_to_liquidity_provision_and_the_costs_of_immediacy.pdf),
  page 5. Published version includes Ignashkina. Industry-relative daily
  reversals use US common shares on NYSE and Amex, 1983-2017 CRSP and
  SIC classifications. Five-day expected return signs drive long and
  short legs. Methods inspected via web. Local PDF export failed.
* P42 and P143. No usable full PDF identified by title lookup for
  these records. For P143 also retain vintage and construction blockers.
* P147. The international extension found by lookup is a different study.
* Wave 05, [Insider Trading Patterns](https://doi.org/10.2139/ssrn.2128127).
  The local SSRN export is a separate full-text review, not new market
  data. The earlier issuer-level coverage failure remains in force.
* Initial 36 other PDFs came from PLOS ONE using Crossref metadata.
  Registry entries identify editions. Reconcile adjacent studies and
  overlapping market samples before counting evidence.

## First run

The 38-paper batch contains 708 pages. The 1719 read packets are distinct
from previews and dynamic merge and brief jobs. The initial order is
two preliminary reviews, the short extreme-price study, SSRN 2128127,
P35, then the remaining PLOS studies. Timing is hardware dependent.
Run paper_receipt.py once for automatic database receipts for completed
briefs. A chain check verifies that every read packet is reachable and
its selected text and page match the saved packet. It cannot verify the
truth of a generated claim. paper_report.py adds source hash checks and
flags anonymous missing-input answers and likely category errors.
Run paper_overnight.py for a temporary nine-hour AC-only idle-sleep
request while the worker runs with jobs remaining. It releases on exit
and does not change Windows settings or override manual sleep.

Run verify_live_paper.py --wait for a bounded first-brief check (two hours).
It polls SQLite every 30 seconds and writes state/papers/live_check.json.
Each completed packet must have a successful matching local call. It exits
early on a terminal failed packet, a pause or a receipt. A zero receipt
count means full end-to-end completion remains unverified. Inspect
paper_report.py output and read the actual source before accepting a claim.

## Initial live receipt

On December 18, 2026 the model completed two previews and a full
four-page PLOS study (DOI 10.1371/journal.pone.0008243). The first
complete brief traced to 15 of 15 read packets through three intermediate
notes. 21 successful live calls, seven checkpoints, no failed jobs.
The descriptive volatility result did not specify an executable timing
rule or comparator. One packet was marked other. P35 preview misclassified
a result as a method. Both previews left data needs unresolved. Retain
these limitations. Next automatic job began reading SSRN 2128127.

Use verify_live_paper.py --wait-progress for a bounded two-hour wait for
a newly verified result. The original --wait checks the first brief and
can immediately return old receipts. A timeout does not imply a crash.
The watchdog now reports the most recent successful model call separately
from worker liveness. check_paper_recovery.py exercises the interrupted
591 and 592 pair on an in-memory copy only. No synthetic calls are
written to the live queue.
