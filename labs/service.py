"""Disposable integrated lab: HTTP admission, workers, ledger/outbox and file sink."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import http.client
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
from queue import Full, Queue
import re
import selectors
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread
from time import monotonic, sleep

from postgres import HERE, command, postgres, sql
from verify_output import inputs, objects, reconcile

KEY = re.compile(r"inventory@2026-01-01T(?:12|13):[0-5]0Z")


def worker(container, db, key, amount, token):
    # Restrict the synthetic request before embedding it in SQL.
    if not KEY.fullmatch(key) or type(amount) is not int or not 1 <= amount <= 1000:
        raise ValueError("invalid synthetic delivery")
    return sql(container, f"SELECT accept_fenced('{key}',{amount},{int(token)});", db)


def attempt(container, db, key, amount, token, crash):
    args = (sys.executable, __file__, "worker", container, db, key, str(amount), str(token))
    if not crash:
        return command(*args)
    with subprocess.Popen((*args, "--pause"), stdout=subprocess.PIPE, text=True) as child:
        try:
            with selectors.DefaultSelector() as selector:
                selector.register(child.stdout, selectors.EVENT_READ)
                if not selector.select(15):
                    raise TimeoutError("worker did not reach post-commit boundary")
                if child.stdout.readline().strip() != f"accepted:{amount}":
                    raise RuntimeError("worker failed before the post-commit boundary")
        finally:
            child.kill()
            child.wait(timeout=5)
    return "worker killed after commit"


@contextmanager
def api(container, db):
    jobs, results = Queue(4), Queue()
    attempts = 0

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            nonlocal attempts
            try:
                if self.path != "/deliver":
                    self.send_error(404)
                    return
                length = int(self.headers.get("Content-Length", "0"))
                if not 1 <= length <= 1024:
                    raise ValueError()
                key, amount, token, crash = json.loads(self.rfile.read(length))
                if (not isinstance(key, str) or not KEY.fullmatch(key) or type(amount) is not int
                        or not 1 <= amount <= 1000 or type(token) is not int
                        or token not in (1, 2) or type(crash) is not bool):
                    raise ValueError()
                jobs.put_nowait((attempts + 1, key, amount, token, crash))
                attempts += 1
            except (ValueError, TypeError):
                self.send_error(400)
                return
            except Full:
                self.send_error(503)
                return
            self.send_response(202)
            self.send_header("Content-Length", str(len(str(attempts))))
            self.end_headers()
            self.wfile.write(str(attempts).encode())

        def setup(self):
            super().setup()
            self.connection.settimeout(3)

        def log_message(self, *_):
            pass

    def work():
        while (job := jobs.get()) is not None:
            ident, *args = job
            try:
                results.put((ident, attempt(container, db, *args)))
            except Exception as exc:
                results.put((ident, exc))

    with HTTPServer(("127.0.0.1", 0), Handler) as server, ThreadPoolExecutor(2) as pool:
        for _ in range(2):
            pool.submit(work)
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()

        def deliver(key, amount, token=1, crash=False):
            connection = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=5)
            try:
                connection.request("POST", "/deliver", json.dumps([key, amount, token, crash]))
                response = connection.getresponse()
                if response.status != 202:
                    raise RuntimeError(f"admission failed: {response.status}")
                ident = int(response.read())
            finally:
                connection.close()
            finished, result = results.get(timeout=40)
            assert ident == finished
            if isinstance(result, Exception):
                raise result
            if crash or result in ("stale", "conflict"):
                print(f"attempt={ident} opportunity={key} result={result}")
            return result

        try:
            yield deliver
        finally:
            server.shutdown()
            thread.join(timeout=5)
            for _ in range(2):
                jobs.put(None)


def rows(container, db, table):
    return [(key, int(amount)) for line in sql(
        container, f"SELECT opportunity,amount FROM {table} ORDER BY opportunity;", db
    ).splitlines() for key, amount in [line.split("|")]]


def publish(container, db, target, stop=False):
    # Retain intent to force redelivery and make a missing file repairable.
    for index, (key, amount) in enumerate(rows(container, db, "outbox")):
        # Values are sourced only from the validated worker and synthetic database.
        sql(container, f"INSERT INTO consumed VALUES ('{key}',{amount}) ON CONFLICT DO NOTHING;", db)
        if stop:
            print("relay stopped after downstream commit, before object")
            return
        persisted = sql(container, f"SELECT amount FROM consumed WHERE opportunity='{key}';", db)
        assert persisted == str(amount), "downstream payload conflict"
        path = target / (key.replace(":", "") + ".json")
        contents = json.dumps([key, amount]) + "\n"
        if path.exists():
            if path.read_text() != contents:
                raise ValueError("existing object differs")
            continue
        # Single relay; atomic replacement is visibility, not power-loss durability.
        staging = target / f".{index}.tmp"
        staging.write_text(contents)
        staging.replace(path)


def verified(container, db, target, expected):
    for actual in (rows(container, db, "ledger"), rows(container, db, "outbox"),
                   rows(container, db, "consumed"), objects(target)):
        result = reconcile(expected, actual)
        if any(result.values()):
            raise AssertionError(result)
    print(f"verified count={len(expected)} total={sum(amount for _, amount in expected)}")


def replay(container, db, target, mode):
    expected = inputs()
    key, amount = expected[0]
    kill_worker = mode in ("replay", "resilience")
    with api(container, db) as deliver:
        if kill_worker:
            result = deliver(key, amount, crash=True)
            assert result == "worker killed after commit"
            assert rows(container, db, "ledger") == [expected[0]]
        token = 1
        if mode == "resilience":
            # The lease issuer advances the store generation before the new owner can act.
            sql(container, "UPDATE generation SET token=2;", db)
            assert deliver(*expected[1], token=1) == "stale"
            assert rows(container, db, "ledger") == [expected[0]]
            print("old lease write rejected, no new effect")
            token = 2
        for k, value in (expected[1:] if kill_worker else expected):
            assert deliver(k, value, token) == f"accepted:{value}"
        if mode == "outbox":
            publish(container, db, target, stop=True)
            assert not objects(target) and len(rows(container, db, "consumed")) == 1
        publish(container, db, target)
        verified(container, db, target, expected)
        for k, value in expected[:3]:
            assert deliver(k, value, token) == f"accepted:{value}"
        assert deliver(key, amount + 1, token) == "conflict"
        print("three identical retries; conflicting payload rejected")
        publish(container, db, target)
        verified(container, db, target, expected)


def restore(container, db, workdir):
    expected = inputs()
    for key, amount in expected[:8]:
        assert worker(container, db, key, amount, 1) == f"accepted:{amount}"
    dump = command("docker", "exec", container, "pg_dump", "-U", "postgres", db)
    for key, amount in expected[8:]:
        assert worker(container, db, key, amount, 1) == f"accepted:{amount}"
    start = monotonic()
    recovered = "delivery_recovered"
    sql(container, f"CREATE DATABASE {recovered};")
    sql(container, dump, recovered)
    missing = reconcile(expected, rows(container, recovered, "ledger"))["missing"]
    assert len(missing) == 2
    print(f"missing at restore={len(missing)}")
    assert rows(container, db, "ledger") == expected
    for key, amount in expected:
        assert worker(container, recovered, key, amount, 1) == f"accepted:{amount}"
    output = workdir / "restored"
    output.mkdir()
    publish(container, recovered, output)
    verified(container, recovered, output, expected)
    print(f"verified restore_seconds={monotonic() - start:.3f}; missing after replay=0")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cases = ("control", "replay", "outbox", "resilience", "restore")
    parser.add_argument("case", choices=("worker", "all", *cases))
    parser.add_argument("args", nargs="*")
    parser.add_argument("--pause", action="store_true")
    settings = parser.parse_args()
    if settings.case == "worker":
        container, db, key, amount, token = settings.args
        print(worker(container, db, key, int(amount), int(token)), flush=True)
        if settings.pause:
            sleep(20)
        return
    for case in (cases if settings.case == "all" else (settings.case,)):
        print(f"case={case}", flush=True)
        with postgres() as container, TemporaryDirectory(prefix="ds-output-") as folder:
            db = "delivery_source"
            sql(container, f"CREATE DATABASE {db};")
            sql(container, (HERE / "schema.sql").read_text(), db)
            workdir = Path(folder)
            target = workdir / "source"
            target.mkdir()
            if case == "restore":
                restore(container, db, workdir)
            else:
                replay(container, db, target, case)


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as exc:
        sys.exit(exc.stderr)
