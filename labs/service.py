"""Disposable integrated lab: HTTP admission, workers, ledger/outbox and file sink."""
import argparse
from concurrent.futures import Future, ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import dataclass
import http.client
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
from queue import Empty, Full, Queue
import re
import selectors
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Barrier, Event, Thread
from time import monotonic
from uuid import uuid4

if __package__:
    from .postgres import HERE, command, postgres, session, sql
    from .verify_output import inputs, objects, reconcile
else:
    from postgres import HERE, command, postgres, session, sql
    from verify_output import inputs, objects, reconcile

KEY = re.compile(r"inventory@2026-01-01T(?:12|13):[0-5]0Z")


def worker(container, db, key, amount, token):
    # Restrict the synthetic request before embedding it in SQL.
    if not KEY.fullmatch(key) or type(amount) is not int or not 1 <= amount <= 1000:
        raise ValueError("invalid synthetic delivery")
    return sql(container, f"SELECT accept_fenced('{key}',{amount},{int(token)});", db)


def attempt(container, db, key, amount, token, crash, post_commit=None):
    args = (sys.executable, __file__, "worker", container, db, key, str(amount), str(token))
    if not crash:
        return command(*args)
    with subprocess.Popen((*args, "--pause"), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          text=True) as child:
        try:
            with selectors.DefaultSelector() as selector:
                selector.register(child.stdout, selectors.EVENT_READ)
                if not selector.select(15):
                    raise TimeoutError("worker did not reach post-commit boundary")
                if child.stdout.readline().strip() != f"accepted:{amount}":
                    raise RuntimeError("worker failed before the post-commit boundary")
            if post_commit:
                post_commit()
        finally:
            child.kill()
            child.wait(timeout=5)
        assert child.returncode < 0, "worker exited without being killed"
    raise TimeoutError("worker killed after commit, before acknowledgement")


class Refused(RuntimeError):
    pass


class Expired(TimeoutError):
    pass


@dataclass
class Ticket:
    ident: str
    deadline: float
    result: Future

    def wait(self, timeout=40):
        return self.result.result(timeout=timeout)


@contextmanager
def api(execute, *, clock=monotonic):
    """HTTP admission with an in-process completion channel for the lab driver."""
    jobs = Queue(4)
    pending_posts = {}

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            if self.path != "/deliver":
                self.send_error(404)
                return
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if not 1 <= length <= 1024:
                    raise ValueError()
                body = json.loads(self.rfile.read(length))
                if not isinstance(body, list):
                    raise ValueError()
                ident, key, amount, token, crash = body
                if (not isinstance(ident, str) or not isinstance(key, str) or not KEY.fullmatch(key)
                        or type(amount) is not int or not 1 <= amount <= 1000
                        or type(token) is not int or token not in (1, 2) or type(crash) is not bool):
                    raise ValueError()
                ticket = pending_posts.pop(ident, None)
                if ticket is None:
                    raise ValueError()
                jobs.put_nowait((ticket, key, amount, token, crash))
            except (ValueError, TypeError):
                self.send_error(400)
                return
            except Full:
                self.send_error(503)
                return
            self.send_response(202)
            self.send_header("Content-Length", str(len(ident)))
            self.end_headers()
            self.wfile.write(ident.encode())

        def setup(self):
            super().setup()
            self.connection.settimeout(3)

        def log_message(self, *_):
            pass

    def work():
        while (job := jobs.get()) is not None:
            ticket, *args = job
            if not ticket.result.set_running_or_notify_cancel():
                continue
            try:
                if clock() >= ticket.deadline:
                    raise Expired("deadline passed before execution")
                ticket.result.set_result(execute(*args))
            except Exception as exc:
                ticket.result.set_exception(exc)

    with HTTPServer(("127.0.0.1", 0), Handler) as server, ThreadPoolExecutor(2) as pool:
        for _ in range(2):
            pool.submit(work)
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()

        def submit(key, amount, token=1, crash=False, *, budget=40):
            ident = uuid4().hex
            ticket = Ticket(ident, clock() + budget, Future())
            pending_posts[ident] = ticket
            connection = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=5)
            try:
                connection.request("POST", "/deliver", json.dumps([ident, key, amount, token, crash]))
                response = connection.getresponse()
                if response.status == 503:
                    raise Refused("queue full: HTTP 503")
                if response.status != 202 or response.read() != ident.encode():
                    raise RuntimeError(f"admission failed: {response.status}")
                return ticket
            finally:
                pending_posts.pop(ident, None)
                connection.close()

        try:
            yield submit
        finally:
            server.shutdown()
            thread.join(timeout=5)
            while True:
                try:
                    ticket, *_ = jobs.get_nowait()
                except Empty:
                    break
                ticket.result.cancel()
            for _ in range(2):
                jobs.put_nowait(None)


def rows(container, db, table):
    return [(key, int(amount)) for line in sql(
        container, f"SELECT opportunity,amount FROM {table} ORDER BY opportunity;", db
    ).splitlines() for key, amount in [line.split("|")]]


def publish(container, db, target, stop=False):
    # Retain intent to force redelivery and make a missing file repairable.
    for index, (key, amount) in enumerate(rows(container, db, "outbox")):
        if not KEY.fullmatch(key) or not 1 <= amount <= 1000:
            raise ValueError("invalid outbox delivery")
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


def generation_lock(container, db, expected):
    first, second = expected[:2]
    with session(container, db) as hold:
        key, value = first
        assert hold(f"BEGIN; SELECT accept_fenced('{key}',{value},1);") == f"accepted:{value}"
        # The second transaction must finish while the first still holds the fence.
        assert worker(container, db, *second, 1) == f"accepted:{second[1]}"
        assert rows(container, db, "ledger") == [second]
        try:
            sql(container, "SET lock_timeout='250ms'; UPDATE generation SET token=2;", db)
        except subprocess.CalledProcessError as exc:
            if "due to lock timeout" not in exc.stderr:
                raise
        else:
            raise AssertionError("generation advanced while a writer held the fence")
        hold("ROLLBACK;")
    assert sql(container, "SELECT token FROM generation;", db) == "1"
    print("different key committed while fence held; generation update blocked")


def relay(container, db, target, *, stop=False):
    args = ("--stop",) if stop else ()
    output = command(sys.executable, __file__, "relay", container, db, str(target), *args)
    if output:
        print(output)


def replay(container, db, target, mode):
    expected = inputs()
    key, amount = expected[0]
    kill_worker = mode in ("replay", "resilience")
    at_commit, release = Event(), Event()
    rendezvous = Barrier(2, timeout=10)

    def post_commit():
        at_commit.set()
        if not release.wait(25):
            raise TimeoutError("driver did not release post-commit worker")

    def execute(*args):
        if args[:2] == expected[-1]:
            rendezvous.wait()
        return attempt(container, db, *args, post_commit=post_commit)

    token = 1
    with api(execute) as submit:
        try:
            if kill_worker:
                first = submit(key, amount, crash=True)
                assert at_commit.wait(18), "worker did not report commit"
                assert not first.result.done()
                assert rows(container, db, "ledger") == [expected[0]]
                if mode == "resilience":
                    relay(container, db, target, stop=True)
                    assert rows(container, db, "consumed") == [expected[0]] and not objects(target)
                    sql(container, "UPDATE generation SET token=2;", db)
                    assert submit(*expected[1], token=1).wait() == "stale"
                    assert rows(container, db, "ledger") == [expected[0]]
                    print("old lease write rejected, no new effect")
                    token = 2
                try:
                    first.wait(timeout=0)
                except TimeoutError:
                    print(f"attempt={first.ident} opportunity={key} unresolved at caller cutoff")
                else:
                    raise AssertionError("caller received an acknowledgement")
        finally:
            release.set()
        if kill_worker:
            try:
                first.wait()
            except TimeoutError as exc:
                assert str(exc) == "worker killed after commit, before acknowledgement"
                print(exc)
            else:
                raise AssertionError("worker acknowledged after being killed")
        for k, value in (expected[1:-1] if kill_worker else expected[:-1]):
            assert submit(k, value, token).wait() == f"accepted:{value}"
        last_key, last_amount = expected[-1]
        assert (last_key, last_amount) not in rows(container, db, "ledger")
        try:
            a = submit(last_key, last_amount, token)
            b = submit(last_key, last_amount, token)
            assert a.ident != b.ident
            assert a.wait() == b.wait() == f"accepted:{last_amount}"
            print(f"raced attempts={a.ident},{b.ident} opportunity={last_key}")
        finally:
            rendezvous.abort()

    if mode == "outbox":
        relay(container, db, target, stop=True)
        assert not objects(target) and rows(container, db, "consumed") == [expected[0]]
    relay(container, db, target)
    verified(container, db, target, expected)
    # New worker pool and completion channel; only the SQL state survives.
    with api(execute) as submit:
        for k, value in expected[:2]:
            ticket = submit(k, value, token=token)
            assert ticket.wait() == f"accepted:{value}"
            print(f"replay attempt={ticket.ident} opportunity={k}")
        assert submit(key, amount + 1, token).wait() == "conflict"
    print("three identical retries (one raced initial execution); one conflict")
    relay(container, db, target)
    verified(container, db, target, expected)
    mutated = [(key, expected[1][1]), (expected[1][0], amount), *expected[2:]]
    assert len(mutated) == len(expected) and sum(v for _, v in mutated) == 55
    assert all(len(items) == 2 for items in reconcile(expected, mutated).values())
    print("same count and sum mutation rejected: two keys have wrong amounts")


def restore(container, db, workdir):
    expected = inputs()
    prefix = expected[:8]
    for key, amount in prefix:
        assert worker(container, db, key, amount, 1) == f"accepted:{amount}"
    original_output = workdir / "source"
    publish(container, db, original_output)
    verified(container, db, original_output, prefix)
    dump = command("docker", "exec", container, "pg_dump", "-U", "postgres", db)
    for key, amount in expected[8:]:
        assert worker(container, db, key, amount, 1) == f"accepted:{amount}"
    assert rows(container, db, "ledger") == expected
    start = monotonic()
    with postgres() as isolated:
        recovered = "delivery_recovered"
        sql(isolated, f"CREATE DATABASE {recovered};")
        sql(isolated, dump, recovered)
        for table in ("ledger", "outbox", "consumed"):
            assert not any(reconcile(prefix, rows(isolated, recovered, table)).values()), table
        assert reconcile(expected, rows(isolated, recovered, "ledger")) == {
            "missing": expected[8:], "unexpected": []}
        print("verified restored prefix: 8 exact keys; missing at restore=2")
        for key, amount in expected:
            assert worker(isolated, recovered, key, amount, 1) == f"accepted:{amount}"
        output = workdir / "restored"
        output.mkdir()
        relay(isolated, recovered, output)
        verified(isolated, recovered, output, expected)
        print(f"verified restore_seconds={monotonic() - start:.3f}; missing after replay=0")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cases = ("fence-lock", "control", "replay", "outbox", "resilience", "restore")
    parser.add_argument("case", choices=("worker", "relay", "all", *cases))
    parser.add_argument("args", nargs="*")
    parser.add_argument("--pause", action="store_true")
    parser.add_argument("--stop", action="store_true")
    settings = parser.parse_args()
    if settings.case == "worker":
        container, db, key, amount, token = settings.args
        print(worker(container, db, key, int(amount), int(token)), flush=True)
        if settings.pause:
            sys.stdin.read(1)
        return
    if settings.case == "relay":
        container, db, target = settings.args
        publish(container, db, Path(target), stop=settings.stop)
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
            if case == "fence-lock":
                generation_lock(container, db, inputs())
            elif case == "restore":
                restore(container, db, workdir)
            else:
                replay(container, db, target, case)


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as exc:
        sys.exit(exc.stderr)
