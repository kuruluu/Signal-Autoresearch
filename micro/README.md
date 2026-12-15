# Local micro-signal worker

## Running independently

The local worker and its watchdog operate independently of the Codex conversation goal. They need the PC awake, local runtime, model, working temperature sensor and authorized files. The worker calls the local Nemotron server for extraction, proposals and review. Python handles registrations, scheduling, numerical tests and replay. No paid inference or automatic publishing is part of this loop. When the queue is exhausted it idles. New operators, data integrations and changes to statistical gates require independent engineering review.

The stock reversal, liquidity and selection audits have separate entries in micro/state/REVIEWED_STUDIES.json. These replays are not new discoveries. The local worker recomputes them from the pinned caches without downloading data. Original and corrected outcomes stay linked in each manifest. Check micro/state/CODEX_HANDOFF.txt for status. A missing local file blocks the replay. After restoring the pinned file, the next worker startup schedules one retry. A changed manifest requires independent review. Run micro/check_reviewed.py while stopped to test integration on an isolated snapshot.

Read [the master plan](../MICRO_SIGNAL_RESEARCH_PLAN.md) on each handoff. The worker verifies the plan digest before each task. A plan change requires review and a new init. Use the separate micro/state workspace for local records. The original cycle log remains the authority for historical evidence.

From the project root in PowerShell, use `powershell -NoProfile -ExecutionPolicy Bypass -File micro/run.ps1 status`. Replace status with start, pause, resume, stop, test or search "Baltic". Pause and stop finish the current request. Resume after a reboot with start. Open micro/state/dashboard.html for summaries. Inspect worker.err and server.log on failure. A single worker lock protects the queue. Three consecutive exceptions stop the worker. Review terminal errors before requeuing. Avoid running init concurrently with a worker.

The Windows launcher uses the bundled Python interpreter with NumPy. For a fresh installation run micro/install.py with that interpreter on a machine with sufficient space on D and about 54 GiB free RAM. The script fetches llama.cpp CPU build b13171 and UD-IQ2_XXS from unsloth/NVIDIA-Nemotron-3.5-Super-VL-120B-A12B-GGUF. It verifies SHA-256 before creating the readiness marker. Interrupted transfers resume on rerun. The local server binds only to loopback and processes one request at a time. No hosted fallback or agent tools. The historical SPY input is a local restricted dependency with a fixed digest. Run init once with that dependency and the existing research workspace available. Run micro/check.py for simulated integration checks.

## Scope

### Throughput check, December 13, 2026

Three sequential replays of cycles 601, 602 and 603 used an isolated in-memory queue with the same extraction prompts, schema and checks. Both configurations used four threads, one slot and live thermal monitoring. Windows process CPU time includes the model server and the Python test client. Average utilization divides CPU seconds by elapsed seconds and 24 logical processors. Model loading and startup checks are excluded.

| Configuration | Elapsed seconds | CPU seconds | Average utilization | Evaluated prompt tokens |
| --- | ---: | ---: | ---: | ---: |
| Original 128-token batch | 204.83 | 812.30 | 16.52% | 357 |
| 64-token batch, prefix checkpoints, polling off, 1.5-second spacing | 185.79 | 720.06 | 16.15% | 229 |

All three complete output records matched exactly. The first request slowed from 79.7 to 86.8 seconds. The next two each reused 64 more tokens. This small sequential sample measures warm server extraction only. Longer records, retries, reviews and cold starts may behave differently.

The queue prioritizes results and interpretations within each existing priority and retry tier, then verification and disposition records. All excerpts remain eligible. The duplicate comparison uses upper bounds before computing the exact similarity ratio. Testing 3,720 historical text pairs produced identical decisions, including 748 positive comparisons, and reduced Python CPU time from 1.58 to 0.38 seconds.

Run `powershell -NoProfile -ExecutionPolicy Bypass -File micro/run.ps1 audit` to compare every historical packet with its original cycle. The audit reports complete cycles separately from processed excerpts. CYCLE_FINDINGS.txt shows the original finding, the selected sentence and the model's headline (interpretation). Each model request sees only its own excerpt. Numeric tokens and overlapping terms are checked against the source. Repeated or unsupported headlines receive one isolated retry, then go to EXTRACTION_REVIEW.txt without creating a signal. A source match is a screening result. Human review is still needed to assess meaning, particularly direction, negation and scope.

The migration on this workstation archived the original notes, reviews, links and signals in local v1 tables. The first three intermediate model tests are saved in v2_tasks. Current historical records use version 3. The audit excludes archived results.

Each historical excerpt is an extraction task, with original evidence in history and model interpretations in tasks and signals. A proposal is unverified. Counts can include synonymous features from different source folders. Reviews run every three successful tasks and can prioritize result files. Proposed changes to statistical rules require new registrations. The worker checks every minute when idle. New logged history can be imported by stopping the worker, running init and restarting.

Alongside extraction, the [sector pathway](IMPLEMENTATION.md) schedules historical transfers and blocked-input reviews. The reference engine schedules eight individual predictors and all 28 pairs on reused 2016–2023 SPY sessions, followed by hypothesis design. Protocols are stored in tasks.packet before scoring. Feature dates are prior to entry. The closure feature is a Friday entry proxy, including holidays in the following holding period. It cannot measure late-Friday pressure. Fixed expanding-window ridge uses no hyperparameter search. Individual bootstrap intervals are descriptive. Repeated dates and multiple comparisons preclude confirmation. Open-only account calculations are fractional exposure proxies with assumed costs. Cash income, real fills, dividend payment delays and intraday drawdowns require separate validation.

No task can send orders, edit the code, publish findings or execute model text. Inspect CODEX_HANDOFF.txt for reviews and candidates. Publish only reviewed aggregate findings and code in waves. Keep the database, reports, downloads, raw observations, logs and credentials local.

### Activity queue v2

See [activity queue](ACTIVITY_QUEUE.md) for the automatic design, registration,
sizing and replay stages. Run python micro/activity_report.py for local status
and reconciliation of completed activity books.
