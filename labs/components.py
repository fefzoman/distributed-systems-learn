"""Opt-in isolated infrastructure exercises. All images must be cached."""
import argparse
from contextlib import ExitStack, contextmanager
import json
import subprocess
from time import monotonic, sleep
from uuid import uuid4

from postgres import command, local_docker

REDIS = "redis:7.4.2-alpine"
ETCD = "quay.io/coreos/etcd:v3.5.21"
PROXY = "ghcr.io/shopify/toxiproxy:2.12.0"
PYTHON = "python:3.13.16-slim-bookworm"
BROKER = "redpandadata/redpanda:v26.2.6"


def retry(check, seconds=25):
    end = monotonic() + seconds
    while True:
        try:
            if check():
                return
        except subprocess.CalledProcessError:
            if monotonic() >= end:
                raise
        if monotonic() >= end:
            raise TimeoutError("component did not reach expected state")
        sleep(.2)


def remove(kind, name):
    args = ("rm", "-fv") if kind == "container" else ("network", "rm")
    try:
        command("docker", *args, name)
    except subprocess.CalledProcessError as exc:
        if "No such" not in exc.stderr and "not found" not in exc.stderr:
            raise


@contextmanager
def environment(networked=False):
    local_docker()
    base = "ds-course-" + uuid4().hex[:12]
    with ExitStack() as cleanup:
        network = "none"
        if networked:
            network = base
            cleanup.callback(remove, "network", network)
            command("docker", "network", "create", "--internal", network)

        def start(alias, image, *args, memory="512m", entrypoint=None):
            name = base + "-" + alias
            cleanup.callback(remove, "container", name)
            entry = ("--entrypoint", entrypoint) if entrypoint else ()
            dns = ("--network-alias", alias) if networked else ()
            command("docker", "run", "--detach", "--pull=never", "--name", name,
                    "--network", network, *dns, "--cpus", "1", "--memory", memory,
                    *entry, image, *args)
            return name

        yield start


def exe(name, *args, data=None, timeout=12):
    return command("docker", "exec", "-i", name, *args, data=data, timeout=timeout)


def redis():
    with environment() as start:
        name = start("redis", REDIS)
        call = lambda *args: exe(name, "redis-cli", "--raw", *args)
        retry(lambda: call("PING") == "PONG")
        assert call("SET", "inventory", "A", "NX", "PX", "1000") == "OK"
        assert call("SET", "inventory", "B", "NX", "PX", "10000") == ""
        retry(lambda: call("GET", "inventory") == "")
        assert call("SET", "inventory", "B", "NX", "PX", "10000") == "OK"
        release = "if redis.call('get',KEYS[1])==ARGV[1] then return redis.call('del',KEYS[1]) else return 0 end"
        assert call("EVAL", release, "1", "inventory", "A") == "0"
        assert call("GET", "inventory") == "B"
        assert call("EVAL", release, "1", "inventory", "B") == "1"
        print("Redis: A expired; B acquired; stale release=0; current release=1")


def etcd():
    with environment(True) as start:
        members = ["node1", "node2", "node3"]
        peer = lambda node: f"http://{node}:2380"
        cluster = ",".join(f"{node}={peer(node)}" for node in members)
        nodes = [start(node, ETCD, "--name", node, "--data-dir", "/tmp/lab",
                       "--initial-cluster", cluster, "--initial-cluster-state", "new",
                       "--initial-advertise-peer-urls", peer(node), "--listen-peer-urls", "http://0.0.0.0:2380",
                       "--advertise-client-urls", f"http://{node}:2379",
                       "--listen-client-urls", "http://0.0.0.0:2379", entrypoint="/usr/local/bin/etcd")
                 for node in members]

        def call(*args):
            return exe(nodes[0], "/usr/local/bin/etcdctl", "--command-timeout=2s", *args)

        retry(lambda: call("put", "inventory", "control") == "OK")
        command("docker", "stop", "-t", "2", nodes[2])
        retry(lambda: call("put", "inventory", "majority") == "OK")
        command("docker", "stop", "-t", "2", nodes[1])
        try:
            call("put", "inventory", "minority")
        except subprocess.CalledProcessError as exc:
            if not any(message in exc.stderr for message in ("deadline exceeded", "etcdserver: request timed out")):
                raise
        else:
            raise AssertionError("minority acknowledged a new write")
        command("docker", "start", nodes[1])
        retry(lambda: call("get", "inventory", "--print-value-only") in ("majority", "minority"))
        # A timed-out proposal can commit after quorum returns, so a new verified write is the retest.
        retry(lambda: call("put", "inventory", "recovered") == "OK")
        assert call("get", "inventory", "--print-value-only") == "recovered"
        print("etcd: two members wrote; one member timed out; restored quorum wrote and read recovered")


def proxy():
    with environment(True) as start:
        backend = start("backend", PYTHON, "python", "-m", "http.server", "8000", "--directory", "/tmp")
        start("proxy", PROXY)
        code = """import json,sys,urllib.request
url, method, body, wait = sys.argv[1:]
request = urllib.request.Request(url, data=body.encode() if body else None, method=method,
                                 headers={"Content-Type": "application/json"})
try:
    with urllib.request.urlopen(request, timeout=float(wait)) as response:
        print(response.status)
except TimeoutError:
    print("timeout")
"""
        def call(url, method="GET", data="", wait="2"):
            return exe(backend, "python", "-c", code, url, method, data, wait)

        base = "http://proxy:8474"
        endpoint = "http://proxy:8666/"
        retry(lambda: call(base + "/proxies") == "200")
        assert call(base + "/proxies", "POST", json.dumps(
            {"name": "delivery", "listen": "0.0.0.0:8666", "upstream": "backend:8000"})) == "201"
        assert call("http://backend:8000/") == call(endpoint) == "200"
        toxic = base + "/proxies/delivery/toxics"
        assert call(toxic, "POST", json.dumps({"name": "delay", "type": "latency",
                    "stream": "downstream", "attributes": {"latency": 800}})) == "200"
        assert call(endpoint, wait=".25") == "timeout"
        assert call(toxic + "/delay", "DELETE") == "204"
        assert call(endpoint, wait=".5") == "200"
        print("Toxiproxy: direct=200 proxied=200 downstream-delayed=timeout repaired=200")


def broker():
    with environment() as start:
        name = start("broker", BROKER, "redpanda", "start", "--mode", "dev-container",
                     "--smp", "1", "--memory", "768M", "--reserve-memory", "0M",
                     "--kafka-addr", "127.0.0.1:9092", "--advertise-kafka-addr", "127.0.0.1:9092",
                     memory="1200m")

        def call(*args, data=None):
            return exe(name, "rpk", "-X", "brokers=127.0.0.1:9092", *args, data=data)

        # One input, no external effect; the group position can be manipulated independently.
        retry(lambda: "delivery" in call("topic", "create", "delivery", "--partitions", "1"))
        call("topic", "produce", "delivery", "--key", "k1", data="amount=1\n")
        fetch = ("topic", "consume", "delivery", "-n", "1", "-f", "%o:%k:%v")
        first = call(*fetch, "-p", "0", "-o", "0")
        assert first == "0:k1:amount=1"
        assert call(*fetch, "-p", "0", "-o", "0") == first
        call("group", "seek", "worker", "--to", "end", "--topics", "delivery", "--allow-new-topics")
        call("topic", "produce", "delivery", "--key", "k2", data="amount=2\n")
        assert call(*fetch, "-g", "worker") == "1:k2:amount=2"
        call("group", "seek", "worker", "--to", "start", "--topics", "delivery")
        assert call(*fetch, "-g", "worker") == first
        print("Kafka protocol: offset 0 reread; group resumed at 1; rewind redelivered 0")


if __name__ == "__main__":
    experiments = {fn.__name__: fn for fn in (redis, etcd, proxy, broker)}
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=experiments)
    try:
        experiments[parser.parse_args().case]()
    except subprocess.CalledProcessError as exc:
        raise SystemExit(exc.stderr)
