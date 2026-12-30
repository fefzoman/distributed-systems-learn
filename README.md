# Distributed systems and data reliability

Open [the first lesson](index.html#DS01) directly in a browser. In this repository root, run:

```sh
python3 labs/ambiguity.py after
python3 labs/ambiguity.py after --dedup
```

Both attempts start with a timeout; the independent effect count changes from two to one. This is a model, not a live-pass result. Next run the PostgreSQL bridge in DS01 when Docker is ready, or continue to [DS02](index.html#DS02). [Curriculum](CURRICULUM.md) · [Coverage and evidence](plan.md) · [Progress tracker](index.html#tracker).

## Setup and use

Bring Python 3.10+, shell and SQL experience; the course explains the distributed mechanisms from first principles. Choose **Study route → Intensive** for week-ordered Contents, Previous/Next and Resume; Full keeps every chapter in ID order. Follow the marked excerpts, shared experiments and stopping points rather than rerunning every full-course component. Lessons, local assets and models do not require a server or another clone. Go, Minikube and Docker Compose are not required for the supplied labs. Optional relative references use standard sibling clone names (including `c-learn`); the narrative and local fixtures stand on their own.

The performance links in DS17–DS19 use the GitHub clone name `perfomance-learn`. If your sibling clone is named `performance-learn`, use the links labeled **local alias** instead. If neither clone is present, use the local exercise described in each lesson.

Pass evidence is separate from completion. Keep independent observations, not just successful commands. Export the progress JSON before moving the repository or switching browsers. Import is an explicit replacement, not a merge. Lab statuses are self-reported; model-only chapters cannot be marked live.

## Verification and live labs

Run `make build` after editing lesson fragments, then `make verify` (Python and Node.js). It checks the generated page, curriculum, available sibling fragments, models, actual loopback admission and reply ordering, negative byte/amount fixtures and tracker compatibility. Missing sibling directories are reported as skips. Run `python3 labs/admission.py` for the two-worker, four-slot schedule without Docker. The optional html-compose browser suite uses installed Chrome and Node 22+: run `node ~/.codex/skills/html-compose/scripts/verify.mjs index.html --cases tests/browser-cases.json` if you have the skill installed.

Live targets are opt-in. Use only an owned local Docker daemon. The scripts use `--pull=never`; cache the images separately if you wish to run them. No database or broker port is published; the project HTTP API binds an ephemeral port on loopback. All data and credentials are fake. Run commands from the repository root:

| Command | Cache first | Evidence |
|---|---|---|
| `make integration-postgres` | `postgres:17` | Two physical SQL sessions, paused streaming standby, prepared transaction, fencing, shared fencing lock, concurrent same-key replay, relay restart, isolated restore and compound failure |
| `python3 labs/components.py proxy` | `ghcr.io/shopify/toxiproxy:2.12.0`, `python:3.13.16-slim-bookworm` | Delayed TCP reply and removable fault |
| `python3 labs/components.py etcd` | `quay.io/coreos/etcd:v3.5.21` | Three-member cluster loses and restores quorum |
| `python3 labs/components.py redis` | `redis:7.4.2-alpine` | Expiring lease and owner-safe release |
| `python3 labs/components.py broker` | `redpandadata/redpanda:v26.2.6` | Kafka protocol position and explicit replay, not Apache Kafka binaries |

`make integration` runs all rows. Runs are bounded, use fresh resources and clean their own containers, anonymous volumes, internal networks and temporary outputs. If interrupted by a hard kill, inspect `docker ps -a --filter name=ds-course-` and remove only resources from your own interrupted run, by exact name. Never prune. No cloud accounts, alerts or existing Kubernetes clusters are involved.

The integrated lab demonstrates one durable PostgreSQL business effect per valid key under tested replay conditions. Its in-memory API queue is not durable and the file sink is not a power-loss-safe or remote object store. The timed restore uses a separately named database in a second disposable instance on the same host; it does not certify a production RTO. The Redis, etcd and Kafka protocol labs are independent, not one production deployment.
