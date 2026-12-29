Implement a complete, independent English course in the current distributed-systems-learn repository. Work directly in this checkout. The curriculum below is the scope. Create the lessons, exercises, runnable supporting files, tests and learning site. A curriculum alone, a plan or a collection of links is insufficient.

## Learner and teaching model

I am a Senior Data/Platform Engineer studying SRE. Assume professional experience with Python, SQL, data pipelines and cloud operations, but teach the mechanisms of this discipline from first principles through production trade-offs. Use Python, Bash, SQL and C where suitable. Exclude Go as a learning dependency. An existing tool written in Go is fine. I prefer long, coherent explanations and mixed study. Avoid a gallery of disconnected cards, tiny lessons and unexplained command lists.

## Subject-specific requirements

Begin with a deterministic Python model of an ambiguous acknowledgement, then a disposable PostgreSQL transaction and a two-session interleaving. Add Kafka, Redis, etcd and Toxiproxy separately when the question requires them. Teach ordering, partitions, consistency, Raft and quorums with explicit event traces and counterexamples. Include a crash matrix, replay test, stale lease with fencing, conflicting payload, transactional outbox, downstream deduplication and a timed restore into a separately named target. Compare sequential simulation with live concurrency. Never generalize a database uniqueness test into end-to-end exactly-once delivery.

## Inspect before editing

1. Confirm the repository and inspect its instructions, status, existing curriculum, docs, tests, website and uncommitted work. Preserve unrelated work and existing stable links. If the directory has an unexpected name, check the project identity before writing. Work solely here. Do not push, publish, change sibling files or use paid services.
2. Read available sibling courses in the same parent directory. Inspect linux/assets/design-system.css, linux/assets/theme.js, linux/05-linux-processes.html, c-learn/lessons/29-file-records.html, k8s-learn/modules/control-loop/linux-and-containers/index.html and sre-learn/assets/shell.html plus its progress behavior. These are references for visual style, teaching depth, labs and navigation. Verify paths against the actual checkout. If unavailable, use the design description below and continue independently. Respect file licenses and attribution.
3. Preserve every module ID, subject, practical outcome and week marker below in CURRICULUM.md. If an existing curriculum differs, reconcile additively and document the mapping. Write a compact plan.md with one row per module, prerequisites, evidence, status and next action. Then begin implementation in this run.

## Reader and content

- Use a static index.html with local assets and durable chapter URLs. Follow the existing Fieldnotes look with warm paper, green links, restrained orange labels, generous spacing, readable serif headings, sans-serif body text, accessible light/dark themes and a mobile contents menu. No CDN, external font dependency or mandatory web server. Use a narrow reading column and horizontal scrolling for wide code and tables.
- Show one clear curriculum, grouped by conceptual progression. Provide Start, Resume, Previous, Next, a week filter or index, and the exact next task. Separate full-course order from the intensive path. The plus-marked topics are fully authored lessons available for later study. Keep one tracker for notes, completion and lab status, with namespaced browser storage, validated JSON import/export and a fallback if storage fails. Never award a live pass for a simulation.
- Treat each ID as a substantial chapter or a clearly anchored section of a coherent chapter. Use one authoring source for each fact and generate navigation and indexes from stable IDs. Keep theory, worked example, exercise, recovery and assessment together. No repeated filler, empty pages, unimplemented buttons or forced external reading.
- Begin with a concrete question and connect the prior result to the new problem. Define terms, explain why the mechanism exists, trace its state changes and boundaries, and show a counterexample that defeats a tempting explanation. Work a numerical or state-transition example completely. Explicitly interpret evidence and distinguish assumptions from observations. Use locally rendered, labeled SVG diagrams when they clarify structure, timing or ownership. Include accessible captions and text equivalents.
- Give each lesson an independently usable lab or focused experiment. Supply exact working directory, prerequisites, inputs, time estimate, prediction, commands, expected output with variable fields explained, one controlled failure, a falsifying observation, repair, verification and scoped cleanup. Provide the files referenced in commands. End with a short transfer problem on changed inputs, a hidden worked answer, an evidence checklist and a clear transition. Use explanatory prose for mechanisms and tables for comparisons.
- Link to the exact relevant sections of sibling repos at the point of use. Provide relative links for side-by-side clones and pinned GitHub fallbacks only when paths, anchors and commits were verified. An absent dependency must not break the local course. Give a short local explanation or fixture and record unresolved links in the authoring tracker. Cite official documentation beside version-sensitive claims. Record tested versions and distinguish illustrative output from an actual run.

## Shared project

Use one ten-minute data delivery service. One opportunity is the pair (source, scheduled UTC interval). A retry retains its key and gains an attempt ID. A good delivery is independently visible and correct strictly before the next interval. The small file contains exactly 101, 102 and 103, one per line in any order. A successful command or HTTP response can still deliver a duplicate or a stale result. File checks alone cannot prove interval freshness. For transactional replay use ten distinct keys with amounts 1 through 10 totaling 55, three identical retries, and an explicit conflicting retry. Keep this separate from the three-record file. Where relevant use a 99.5% objective over 4,320 intervals and explain the 21-versus-22 boundary. Use these conventions where they illuminate the subject. Create local synthetic fixtures so a learner can work without another repository.

## Delivery and verification

- Start with a complete vertical slice of the first substantive chapter, working navigation and one tested failure/recovery exercise. Inspect it, then continue through every module. Maintain plan.md as you work. For a hard execution limit, finish the current coherent unit, label unverified work accurately and record the next exact task. Do not require approval between modules. Never claim unfinished content is complete.
- Add README.md with the shortest path to the first lesson, prerequisites, scope, lab setup and verification. Provide make verify for local, deterministic checks and separate explicit opt-in integration tests. Test curriculum coverage, unique URLs, links and fragments, asset existence, fixtures, negative controls and navigation. Run applicable linters, tests and builds. If a browser is available, verify desktop and mobile, both themes, keyboard navigation, resume, export/import and direct links. Check that changing one answer or fixture makes the relevant test fail.
- Run live labs only against owned, isolated disposable resources. Use fake credentials and synthetic data, bound resource use and timeouts, and clean only lab-created resources. Never prune the host, use shared clusters, expose secrets, change live cloud infrastructure or send real alerts. If a dependency is unavailable, run independent checks and record precisely what was blocked. Distinguish authored, statically checked, simulated and live verified.
- Finish with the paths to open, a coverage table, commands run and outcomes, outstanding gaps and the next lesson. A chapter passes editorial review only if someone can explain the mechanism, predict a changed case, run the exercise and verify recovery without guessing a missing step.

## Authoritative curriculum for this course

# Distributed systems and data reliability

**distributed-systems-learn · Month 3 · 22 modules · Target depth 5/5**

Explain partial failure and guarantee a single durable business effect under the tested replay conditions.

**Prerequisites** · Processes, TCP, SQL, Python, container networking and the month-one C checker.

**Tools** · Python, PostgreSQL, Kafka, Redis, etcd, Docker Compose, Minikube and Toxiproxy. Start with PostgreSQL and add one dependency at a time.

Follow module order for the complete course. For the intensive path, complete the numbered weeks first. A plus sign marks further study.

| ID | Week | Topic | Practical outcome |
|---|---|---|---|
| DS01 | 9 | System models and partial failure | Draw API, queue, worker, store and verifier boundaries. Identify ambiguous outcomes. |
| DS02 | 9 | Time and ordering | Separate wall time, monotonic duration, causal ordering and logical clocks. |
| DS03 | 9 | Network uncertainty | Compare delayed, dropped and refused requests. Explain the limits of timeout-based failure detection. |
| DS04 | 9 | Consistency | Test stale reads, read-your-writes and monotonic reads against a delayed replica model. |
| DS05 | 9 | CAP and PACELC | Defend a choice during a partition and a separate latency trade-off in normal operation. |
| DS06 | 9 | Replication | Compare synchronous and asynchronous acknowledgement and measure lag after a write. |
| DS07 | + | Partitioning and sharding | Choose a key, provoke skew and design rebalancing without losing identity. |
| DS08 | + | Quorums and consensus | Calculate intersecting replica sets and explain which additional guarantees the protocol needs. |
| DS09 | + | Raft and leader election | Trace terms, log replication, majority commit and the effect of losing quorum in etcd. |
| DS10 | 10 | Locks, leases and fencing | Pause a worker across lease expiry and reject its stale write with a version check. |
| DS11 | 10 | Transactions and isolation | Reproduce an anomaly in two PostgreSQL sessions. Compare isolation, locking and retry choices. |
| DS12 | + | 2PC and sagas | Trace a coordinator failure and design a compensating operation for a multi-service workflow. |
| DS13 | 10 | Message delivery | Compare acknowledgement before and after commit. Trace Kafka offsets and consumer redelivery. |
| DS14 | 10 | Idempotency | Enforce a stable business key. Return identical results on retries and surface payload conflicts. |
| DS15 | 10 | Outbox and CDC | Commit state and publication intent together. Test redelivery at the downstream consumer. |
| DS16 | 9 | Timeouts and retries | Propagate a total deadline, cap attempts and randomize backoff. Classify permanent errors. |
| DS17 | 11 | Backpressure | Bound a queue and worker pool. Measure refusal, queue age and cancellation under saturation. |
| DS18 | 11 | Circuit breakers and bulkheads | Isolate dependency pools and compare closed, open and half-open recovery. |
| DS19 | 11 | Cascading failures | Quantify retry amplification and prevent a slow dependency from exhausting healthy capacity. |
| DS20 | 10 | Integrity and replay | Reconcile source keys, multiplicities and amounts. Repair missing intervals without erasing historical misses. |
| DS21 | 10 | Backup and restoration | Restore a clean target, replay retained inputs and measure verified recovery time and lost data. |
| DS22 | 12 | Resilience testing | Inject one failure at a time, then combine two. Capture the control, stop rule, mitigation and retest. |

## Integrated lab

Build a Python API, queue, bounded workers, PostgreSQL ledger, object output and independent verifier. Kill a worker after commit. Retry three of ten IDs, submit a conflict and restore to a separate target. Repeat with lag or an expired lease.

**Pass criteria** · Show one effect per valid key, ten outputs totaling 55 for inputs 1–10, one explicit conflict and no additional effects after replay. Measure recovery and document effects outside the transaction.
