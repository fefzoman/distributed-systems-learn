"""Deterministic, discrete experiments; seconds and ticks are synthetic."""
import argparse
from collections import Counter, deque
from itertools import combinations
from random import Random


def clocks(fault):
    a = 4 + 1
    b = 2 + 1 if fault else max(2, a) + 1
    return f"wall-send=100 wall-receive=95 elapsed=2 logical={a}->{b}"


def replica(fault):
    version = 1
    # Two separate clients: one wrote v2; the other only observed it.
    writer_floor, reader_floor = 2, 2

    def read(floor):
        return version if version >= floor or fault else "wait"

    writer, reader = read(writer_floor), read(reader_floor)
    newcomer = read(0)
    version = 2
    return f"writer={writer} returning-reader={reader} newcomer={newcomer} after-catchup={read(2)}"


def partition(fault):
    # A acknowledges a write; B has not heard it when a read starts.
    a, b = 2, 1
    remote = b if fault else "unavailable"
    return f"A-ack={a} B-read={remote} healthy-local=2ms healthy-remote=17ms"


def replication(fault):
    local, flush, apply = 2, 7, 9
    ack = local if fault else flush
    return f"ack={ack}ms replica-flush={flush}ms visible={apply}ms gap={apply-ack}ms"


def shards(fault):
    items = ["inventory"] * 8 + ["prices", "orders"]
    buckets = Counter(0 if source == "inventory" and fault else i % 3
                      for i, source in enumerate(items))
    costs = [0, 0, 0]
    for i in range(len(items)):
        costs[i % 3] += 100 if i == 1 and fault else 1
    return f"load={sorted(buckets.values(), reverse=True)} keys={len(items)} balanced-cost={costs}"


def quorums(fault):
    members = "ABCDE"
    r, w = (2, 3) if fault else (3, 3)
    reads, writes = [set(x) for x in combinations(members, r)], [set(x) for x in combinations(members, w)]
    return f"read={r} write={w} minimum-intersection={min(len(a & b) for a in reads for b in writes)}"


def raft(fault):
    logs = {"A": [], "B": [], "C": []}
    logs["A"].append((1, "x"))
    if fault:
        logs["B"].append((1, "x"))
    ack = sum(log == logs["A"] for log in logs.values()) >= 2
    # A disappears; B wins term 2 with C's vote, then replicates a current-term entry.
    logs["B"].append((2, "y"))
    logs["C"] = logs["B"][:]
    return f"term1-committed={ack} term2-committed={','.join(v for _, v in logs['B'])}"


def lease(fault):
    expires, resume = 3, 6
    owner_token, current_token = 1, 2
    assert resume > expires
    value = "A late" if fault or owner_token == current_token else "B"
    return f"expired-at={expires} resumed-at={resume} stored={value}"


def saga(fault):
    events = {"reserve:K": -1}
    for attempt in (1, 2):
        events[f"release:K:{attempt}" if fault else "release:K"] = 1
    return f"initial=10 final={10 + sum(events.values())} effects={len(events)}"


def delivery(fault):
    # A single original record at partition offset 41. The committed cursor is next.
    cursor, effects = 41, 0
    if fault:
        cursor = 42  # acknowledge, then crash before commit
    else:
        effects = 1  # business commit, then crash before broker acknowledgement
    redelivered = cursor == 41
    if redelivered:
        cursor += 1  # replay under a stable key, so no second effect
    return f"redelivered={redelivered} next={cursor} effects={effects}"


def request(status, fault):
    budget, now, count = 90, 0, 0
    jitter = Random(7)
    while count < 4 and now < budget:
        count += 1
        now += 35 if fault else min(35, budget - now)
        if status == "permanent":
            break
        if count < 4 and now < budget:
            now += min(jitter.randint(0, 10 * 2 ** (count - 1)), budget - now)
    return count, now


def retries(fault):
    count, now = request("transient", fault)
    permanent, _ = request("permanent", fault)
    return f"attempts={count} elapsed={now}ms deadline=90ms permanent-attempts={permanent}"


def pressure(fault):
    queue = deque()
    capacity, workers, ttl = (100 if fault else 3), 2, 2
    refused = cancelled = max_age = 0
    for tick in range(5):
        if tick < 3:
            for _ in range(4):
                if len(queue) == capacity:
                    refused += 1
                else:
                    queue.append(tick)
        if tick % 2 == 0:
            for _ in range(workers):
                while queue and tick - queue[0] > ttl:
                    max_age = max(max_age, tick - queue.popleft())
                    cancelled += 1
                if queue:
                    max_age = max(max_age, tick - queue.popleft())
    return f"refused={refused} cancelled={cancelled} max-dequeued-age={max_age} queued={len(queue)}"


def breaker(fault):
    state, states = "closed", []
    failures = healthy = 0
    for tick in range(5):
        blocked = state == "open" and tick < 4
        if not blocked:
            if state == "open":
                states.append("half-open")
            # Two bad calls occupy both shared slots until the next tick.
            healthy += int(not fault or tick >= 4)
            if tick < 4:
                failures += 1
                if failures == 2:
                    state = "open"
            else:
                state = "closed"
        else:
            healthy += 1
        states.append(state)
    return f"states={'/'.join(states)} healthy-served={healthy}/5"


def cascade(fault):
    attempts = 12 * (3 if fault else 1) ** 3
    return f"leaf-attempts={attempts} capacity=60 excess={max(0, attempts-60)}"


MODELS = {fn.__name__: fn for fn in (clocks, replica, partition, replication, shards, quorums,
                                    raft, lease, saga, delivery, retries, pressure, breaker, cascade)}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", choices=MODELS)
    parser.add_argument("--fault", action="store_true")
    args = parser.parse_args()
    print(MODELS[args.model](args.fault))
