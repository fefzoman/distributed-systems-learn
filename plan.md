# Mechanisms and evidence

Authored chapters live in `lessons/`; `make build` regenerates `index.html`. Full order preserves optional chapters and bookmarks; intensive order is 9 → 10 → 11 → 12, with DS16 moved into week 9. Use the stops in each chapter to share runs within the existing study blocks.

| ID | Mechanism | Authored path | Changed case | Evidence / verification |
|---|---|---|---|---|
| DS01 | Partial failure and ownership | [DS01](lessons/DS01.html) | Same timeout, different commit histories | One/two/one effect test; live SQL bridge passed |
| DS02 | UTC, monotonic elapsed and causality | [DS02](lessons/DS02.html) | Wall inversion, failed clock merge | 5→6 vs 5→3 tested |
| DS03 | Transport versus application outcomes | [DS03](lessons/DS03.html) | Before-send timeout versus after-effect delay | Same client symptom, different loopback effect tested; live proxy passed |
| DS04 | Read floors and real-time order | [DS04](lessons/DS04.html) | Returning/writer/newcomer read v1 | Floor violations and catch-up tested |
| DS05 | CAP and PACELC | [DS05](lessons/DS05.html) | A commits, B isolated | Refusal vs v1; 2/17 ms model tested |
| DS06 | WAL transport, durability and apply | [DS06](lessons/DS06.html) | Remote flush while read is stale | 2/7 ms gaps tested; live standby passed |
| DS07 | Shard placement and authority | [DS07](lessons/DS07.html) | Same key counts, one expensive key | cost [4,102,3] tested; moved-key epoch reasoning |
| DS08 | Intersection and voting constraints | [DS08](lessons/DS08.html) | C can double-vote | R+W intersection matrix tested |
| DS09 | Terms, log matching and commit | [DS09](lessons/DS09.html) | Old leader returns with uncommitted x | Prefix trace tested; Case B; live etcd passed |
| DS10 | Resource-side fencing | [DS10](lessons/DS10.html) | Different keys share lock; token advance conflicts | Expired-owner model tested; live SQL fence-lock and Redis passed |
| DS11 | Isolation and lost update | [DS11](lessons/DS11.html) | Two literal 11 updates vs atomic increments | live 11/12/40001 path passed |
| DS12 | Prepared decisions and compensation | [DS12](lessons/DS12.html) | Unresolved prepare vs duplicated release | Saga 10/11 tested; live prepared participant passed |
| DS13 | Commit versus consumer offset | [DS13](lessons/DS13.html) | Crash on either side of ack | Offset/effect model tested; live Kafka protocol (Redpanda) passed |
| DS14 | Stable key and unique constraint | [DS14](lessons/DS14.html) | Killed worker, raced absent key and conflicting amount | Independent ten-key fixture and bad-value test; live SQL race and replay passed |
| DS15 | Atomic intent and external publication | [DS15](lessons/DS15.html) | Consumer commit without object; fresh relay process | live consumed/object divergence and relay restart passed |
| DS16 | Total deadline and retry policy | [DS16](lessons/DS16.html) | Third wait has 11 ms remaining | 90/114 ms test; Case A |
| DS17 | Bounded admission and per-attempt results | [DS17](lessons/DS17.html) | Seventh refused; reverse completion; cancelled/expired | Repeated loopback schedule, cleanup and pressure model tested |
| DS18 | Bulkheads and half-open probes | [DS18](lessons/DS18.html) | Same breaker, shared worker pool | 3/5 vs 5/5 model tested |
| DS19 | Multiplicative feedback | [DS19](lessons/DS19.html) | 324 leaf calls from 12 offers | Contained 12 vs 324 tested; Case D |
| DS20 | Byte integrity and independent freshness | [DS20](lessons/DS20.html) | Same count/sum swap; exact window closure | Byte, report and deliberate bad CLI tests |
| DS21 | Isolated restore and retained replay | [DS21](lessons/DS21.html) | Verified eight-key prefix, two missing keys | Case C; live second-container restore passed |
| DS22 | Overlap and operational verification | [DS22](lessons/DS22.html) | Delayed reply, relay stop and stale token | Incident E offline; live compound injection passed |

Model milliseconds and fixture UTC observations are not live latency or freshness results. Docker targets deliberately use cached images and only uniquely named local resources. `make build` and `make verify` pass (12 Python tests, 3 Node tests). The loopback regression repeats the deterministic schedule three times and checks driver failure releases queued waiters. The negative CLI checks reject duplicate records and swapped ledger values before the repaired controls pass.

`make integration-postgres` and `make integration-components` pass separately using cached local images after the initial daemon connection failure. PostgreSQL 17.11 reconciles the ten exact effects and total 55 after worker and relay restart, three identical retries, a conflict and an old-generation rejection. Restore independently verifies the eight-key prefix before replay and all ten keys after it.

The C sibling was absent in the workspace. The standard `c-learn/lessons/29-file-records.html#record-contract` resolution was checked in a disposable layout with upstream lesson 29; other sibling links were checked against installed files. The stock Chrome harness reports the absent optional C link at both sizes in this checkout, not a reader failure. The inline contract and fixtures require no C checkout. Chrome passed 326 checks in the disposable layout, including both 1440 px and 390 px, native keyboard navigation, and importing a v1 backup and resuming after reload.

Limits: no broker-to-SQL atomic transaction, persistent queue, remote object store, cross-host disaster recovery or power-loss guarantee. A timed-out running operation cannot be rolled back by its caller. Start with [DS01](index.html#DS01).
