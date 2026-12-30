# Distributed systems and data reliability

**distributed-systems-learn · Month 3 · 22 modules · Target depth 5/5**

Explain partial failure and guarantee a single durable business effect under the tested replay conditions.

**Prerequisites** · Processes, TCP, SQL, Python and container networking. The C record checker has a local byte-contract equivalent in DS20.

**Tools** · Python; optional local Docker labs use PostgreSQL, Redpanda (Kafka protocol), Redis, etcd and Toxiproxy. No Compose, Minikube or Go toolchain is required. Start with PostgreSQL and add one dependency at a time.

Follow module order for the complete course. For the intensive path choose Intensive in the reader; it sorts by scheduled week and skips the plus-marked IDs. Each assigned lesson states its excerpt, experiment, stop and reusable evidence. A plus sign marks further study.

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
