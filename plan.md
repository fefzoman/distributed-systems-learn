# Implementation and acceptance

Source of scope: [CURRICULUM.md](CURRICULUM.md), unchanged. Baseline: senior data/platform engineer, new to distributed guarantees. Follow IDs in order for the whole course; week 9 moves DS16 forward and skips optional DS07–09/12, so no intensive lesson may rely on them.

| Lesson | Entry knowledge | Evidence target | Status | Next action |
|---|---|---|---|---|
| [DS01](index.html#DS01) | Python and process basics | deterministic retries | Accepted; Model + live SQL bridge | Run [DS01 experiment](index.html#DS01-lab) |
| [DS02](index.html#DS02) | DS01 | clock trace | Accepted; Model verified | Run [DS02 experiment](index.html#DS02-lab) |
| [DS03](index.html#DS03) | DS01–02 | loopback / proxy | Accepted; Loopback + Toxiproxy verified | Run [DS03 experiment](index.html#DS03-lab) |
| [DS04](index.html#DS04) | DS02–03 | session guarantees | Accepted; Model verified | Run [DS04 experiment](index.html#DS04-lab) |
| [DS05](index.html#DS05) | DS03–04 | partition decisions | Accepted; Model verified | Run [DS05 experiment](index.html#DS05-lab) |
| [DS06](index.html#DS06) | DS04–05 | ack/lag | Accepted; Model + PostgreSQL streaming verified | Run [DS06 experiment](index.html#DS06-lab) |
| [DS07](index.html#DS07) | DS06 or DS04 | skew and routing epoch | Accepted; Model verified | Run [DS07 experiment](index.html#DS07-lab) |
| [DS08](index.html#DS08) | DS06 | quorum intersections | Accepted; Model verified | Run [DS08 experiment](index.html#DS08-lab) |
| [DS09](index.html#DS09) | DS08 | term and quorum loss | Accepted; Trace + live etcd verified | Run [DS09 experiment](index.html#DS09-lab) |
| [DS10](index.html#DS10) | DS02, DS04 | fenced write | Accepted; Model + Redis lease + SQL fencing verified | Run [DS10 experiment](index.html#DS10-lab) |
| [DS11](index.html#DS11) | DS01, DS10 | two SQL sessions | Accepted; Two live PostgreSQL sessions verified | Run [DS11 experiment](index.html#DS11-lab) |
| [DS12](index.html#DS12) | DS11 | prepared and compensated state | Accepted; Saga model + live prepared participant verified | Run [DS12 experiment](index.html#DS12-lab) |
| [DS13](index.html#DS13) | DS01, DS11 | offset / effect crash matrix | Accepted; Crash model + live Kafka protocol (Redpanda) verified | Run [DS13 experiment](index.html#DS13-lab) |
| [DS14](index.html#DS14) | DS11, DS13 | stable key, replay, conflict | Accepted; Live PostgreSQL replay and conflict verified | Run [DS14 experiment](index.html#DS14-lab) |
| [DS15](index.html#DS15) | DS13–14 | outbox and sink replay | Accepted; Live downstream replay and object repair verified | Run [DS15 experiment](index.html#DS15-lab) |
| [DS16](index.html#DS16) | DS02–03 | deadline budget | Accepted; Model verified | Run [DS16 experiment](index.html#DS16-lab) |
| [DS17](index.html#DS17) | DS16 | bounded admission | Accepted; Model verified | Run [DS17 experiment](index.html#DS17-lab) |
| [DS18](index.html#DS18) | DS16–17 | isolated pools | Accepted; Model verified | Run [DS18 experiment](index.html#DS18-lab) |
| [DS19](index.html#DS19) | DS16–18 | amplification | Accepted; Model verified | Run [DS19 experiment](index.html#DS19-lab) |
| [DS20](index.html#DS20) | DS01, DS14–15 | independent reconciliation | Accepted; Fixture mutation + live ledger reconciliation verified | Run [DS20 experiment](index.html#DS20-lab) |
| [DS21](index.html#DS21) | DS11, DS20 | timed clean restore | Accepted; Timed independent restore verified | Run [DS21 experiment](index.html#DS21-lab) |
| [DS22](index.html#DS22) | Core weeks | fault matrix and integrated retest | Accepted; Live compound worker/SQL fault verified | Run [DS22 experiment](index.html#DS22-lab) |

## Learner review and visual decisions

The checkout had specifications but no lessons, runnable experiments or reader. Authoring and follow-up review covered 22/22 chapters in both prerequisite orders (structured simulation, not a human completion study). DS01–06 establish opportunity identity, causality, timeout ambiguity, session floors, partition choices and replication stages. DS07–09 apply those stages to keys, replica sets and majority decisions; intensive readers can skip them before fencing because DS10 defines lease generations independently. DS10–15 establish the store boundary, version checking, transactions, offsets and durable replay. DS16 only requires clocks and network uncertainty, so it works in week 9. DS17–19 extend budget reasoning through the pools. DS20–22 apply the same key to historical misses, recovery and fault-driven verification.

Major traps corrected while writing/reviewing: a timeout cannot distinguish the two commit histories (DS01); session watermarks must protect both readers and writers, without claiming global linearizability (DS04); remote flush is not replay (DS06); an etcd timeout is not final abort (DS09); a transaction’s conflict and a relay’s missing object are separate recovery decisions (DS14–15); timing restore ends at independent verification (DS21); the capstone isolates failures before combining two (DS22). Each exercise has a control or contrast, a falsifier, repair and transfer answer. Lab evidence is distinguished from theory and from production guarantees.

Topology is most useful for DS01 (who owns which edge) and DS15 (what is inside each commit). DS13 uses a crash-point matrix, which makes comparison across all crash placements more direct than a diagram. Other chapters use explicit causal/event traces, worked arithmetic or executable schedules as the smallest useful representation; production measurements are not inferred from them.

Visual references: Linux process lesson and theme; Kubernetes first listener and diagram; C records contract (checkout is `../C-lern`); SRE shell and progress backup. No sibling code or assets copied. Course links provide the checked sibling sections and pinned source lines; the course works independently.

## Verification ledger

- `make verify`: generated page in sync; six Python checks (22 chapter IDs, next/previous, optional and required links/assets/fragments, loopback outcomes, all model branches, fixtures and one-byte-level mutation) and two Node progress tests. The mutated copy of the good file fails the CLI with status 1; the unmodified fixture passes. JSON progress round-trip, invalid-import retention, storage fallback and model/live eligibility are exercised by the tracker tests.
- html-compose: 25 objects, two labeled SVG diagrams; Chrome smoke/custom checks at desktop and 390 CSS pixels cover theme, start, assessment disclosure, next link and resume. Figure previews were also inspected in light and dark. An additional headless Chrome check exercised direct chapter routes, browser File input, rejected an invalid backup, inspected the exported Blob and checked resume. OS picker/download UI was not manually tested. This is not a screen-reader or full accessibility audit.
- `make integration`: local Docker 29.1.3, Python 3.13.18, Node 22.24.0, Chrome 159, PostgreSQL 17.11, Redis 7.4.2, etcd 3.5.21, Toxiproxy 2.12.0 and Redpanda 26.2.6. Live ledger and files reconcile to 10 / 55; three identical retries preserve effects, conflicting payload and stale generation are rejected. The restore target starts two keys short, then reaches 10 / 55 with zero missing; observed verified durations were 4.860 s and 12.222 s in separate runs. The latency/restore times are observations of these intentionally small local runs, not benchmarks. A rerun passed the PostgreSQL and service targets but surfaced an alternate etcd timeout diagnostic; after accepting that bounded failure, the complete component target passed again.
- Not exercised: Apache Kafka binaries (Redpanda supplies the Kafka protocol), Compose/Minikube deployment, distributed object storage, cloud recovery or power-loss durability. The lease-generation change in the capstone is an explicit state change, not a production lease clock. Live-pass labels apply only to the actual component and boundary exercised.

Next learner task: open [DS01](index.html#DS01), predict both histories and run its experiment before starting the PostgreSQL bridge.
