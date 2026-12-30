"""Opt-in PostgreSQL experiments, with no published database port."""
import argparse
from contextlib import contextmanager
import os
from pathlib import Path
from queue import Queue
import subprocess
from threading import Thread
from time import monotonic, sleep
from uuid import uuid4

HERE = Path(__file__).resolve().parent


def command(*args, data=None, timeout=30):
    return subprocess.run(args, input=data, text=True, capture_output=True,
                          check=True, timeout=timeout).stdout.strip()


def local_docker():
    if not __debug__:
        raise SystemExit("Run without -O: lab assertions are part of the experiment.")
    host = os.environ.get("DOCKER_HOST") if not os.environ.get("DOCKER_CONTEXT") else None
    if not host:
        host = command("docker", "context", "inspect", "--format", "{{.Endpoints.docker.Host}}")
    if not host.startswith(("unix://", "npipe://")):
        raise SystemExit("Use an owned local Docker engine (Unix socket or named pipe).")
    try:
        command("docker", "info", "--format", "{{.ServerVersion}}", timeout=8)
    except subprocess.CalledProcessError as exc:
        raise SystemExit(exc.stderr.strip()) from None


@contextmanager
def postgres():
    local_docker()
    name = f"ds-course-{uuid4().hex[:12]}"
    try:
        command("docker", "run", "--pull=never", "--detach", "--name", name,
                "--network", "none", "--memory", "512m", "--cpus", "1",
                "--env", "POSTGRES_PASSWORD=lab-only", "postgres:17", "postgres",
                "-c", "statement_timeout=5000", "-c", "max_prepared_transactions=5")
        end = monotonic() + 30
        while True:
            try:
                # TCP inside this container only; initdb's temporary server uses Unix sockets.
                command("docker", "exec", name, "pg_isready", "-h", "127.0.0.1", timeout=5)
                break
            except subprocess.CalledProcessError:
                if monotonic() >= end:
                    raise
                sleep(.2)
        print(sql(name, "SHOW server_version;"), flush=True)
        yield name
    finally:
        # docker run may have created the container even if startup failed.
        try:
            command("docker", "rm", "-fv", name)
        except subprocess.CalledProcessError as exc:
            if "No such container" not in exc.stderr:
                raise


def psql(name, db="postgres"):
    return ("docker", "exec", "-i", name, "psql", "-XqAt", "-U", "postgres",
            "-d", db, "-v", "ON_ERROR_STOP=1")


def sql(name, query, db="postgres"):
    return command(*psql(name, db), data=query + "\n")


@contextmanager
def session(name, db="postgres"):
    with subprocess.Popen(psql(name, db), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, text=True, bufsize=1) as proc:
        lines = Queue()

        def read():
            for line in proc.stdout:
                lines.put(line.rstrip("\n"))
            lines.put(None)

        reader = Thread(target=read, daemon=True)
        reader.start()

        def execute(query):
            proc.stdin.write(query + "\n\\echo ds-command-end\n")
            proc.stdin.flush()
            result = []
            while (line := lines.get(timeout=8)) != "ds-command-end":
                if line is None:
                    raise RuntimeError("\n".join(result) or "psql exited before the barrier")
                result.append(line)
            return "\n".join(result)

        try:
            yield execute
        finally:
            proc.stdin.close()
            try:
                proc.wait(timeout=8)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
            reader.join(timeout=2)


def isolation(name):
    sql(name, "CREATE TABLE inventory(n int); INSERT INTO inventory VALUES (10);")
    with session(name) as a, session(name) as b:
        a("BEGIN; UPDATE inventory SET n=11;")
        assert b("SELECT n FROM inventory;") == "10"
        a("ROLLBACK;")
        assert b("SELECT n FROM inventory;") == "10"
        print("uncommitted=10 rollback=10")
        a("BEGIN;")
        b("BEGIN;")
        old_a, old_b = (int(x("SELECT n FROM inventory;")) for x in (a, b))
        a(f"UPDATE inventory SET n={old_a+1}; COMMIT;")
        b(f"UPDATE inventory SET n={old_b+1}; COMMIT;")
        observed = a("SELECT n FROM inventory;")
        assert observed == "11"
        print("two reads=10,10 lost-update=11")
        sql(name, "UPDATE inventory SET n=10;")
        for actor in (a, b):
            actor("BEGIN; UPDATE inventory SET n=n+1; COMMIT;")
        observed = a("SELECT n FROM inventory;")
        assert observed == "12"
        print("atomic increments=12")
        a("\\set VERBOSITY verbose\nBEGIN ISOLATION LEVEL REPEATABLE READ; SELECT n FROM inventory;")
        b("UPDATE inventory SET n=n+1;")
        try:
            a("UPDATE inventory SET n=n+1; COMMIT;")
        except RuntimeError as exc:
            if "40001" not in str(exc):
                raise
            assert sql(name, "SELECT n FROM inventory;") == "13"
        else:
            raise AssertionError("stale transaction should be rejected")
        sql(name, "BEGIN ISOLATION LEVEL SERIALIZABLE; UPDATE inventory SET n=n+1; COMMIT;")
        assert sql(name, "SELECT n FROM inventory;") == "14"
        print("repeatable-read update rejected; fresh retry=14")


def prepared(name):
    sql(name, "CREATE TABLE reservation(n int);")
    sql(name, "BEGIN; INSERT INTO reservation VALUES (1); PREPARE TRANSACTION 'ds-order';")
    assert sql(name, "SELECT count(*) FROM reservation;") == "0"
    assert sql(name, "SELECT gid FROM pg_prepared_xacts;") == "ds-order"
    sql(name, "COMMIT PREPARED 'ds-order';")
    assert sql(name, "SELECT count(*) FROM reservation;") == "1"
    print("session gone: prepared=ds-order visible=0; resolved visible=1")


def fencing(name):
    sql(name, "CREATE TABLE fence(token int, result text); INSERT INTO fence VALUES (1,'A');")
    sql(name, "UPDATE fence SET token=2,result='B';")
    query = "UPDATE fence SET result='A late' WHERE token=1 RETURNING token;"
    assert not sql(name, query)
    assert sql(name, "SELECT token,result FROM fence;") == "2|B"
    print("stale updated=0 winner=2|B")


def replication(name):
    def admin(*args):
        return command("docker", "exec", "-u", "postgres", name, *args)

    def standby(query):
        return command(*psql(name), "-h", "127.0.0.1", "-p", "55432", data=query + "\n")

    def until(check):
        end = monotonic() + 10
        while not check():
            if monotonic() >= end:
                raise TimeoutError("standby did not reach the expected state")
            sleep(.1)

    sql(name, "CREATE TABLE replica_demo(n int);")
    admin("pg_basebackup", "-d",
          "host=127.0.0.1 user=postgres password=lab-only application_name=standby",
          "-D", "/tmp/course-standby", "-R", "-X", "stream")
    try:
        admin("pg_ctl", "-D", "/tmp/course-standby", "-o", "-p 55432 -k /tmp -c max_prepared_transactions=5",
              "-l", "/tmp/course-standby.log", "-w", "start")
    except subprocess.CalledProcessError as exc:
        raise RuntimeError(admin("cat", "/tmp/course-standby.log")) from exc
    sql(name, "ALTER SYSTEM SET synchronous_standby_names = 'standby';")
    sql(name, "SELECT pg_reload_conf();")
    until(lambda: sql(name, "SELECT sync_state FROM pg_stat_replication;") == "sync")
    for policy, amount in (("local", 1), ("on", 2)):
        standby("SELECT pg_wal_replay_pause();")
        until(lambda: standby("SELECT pg_get_wal_replay_pause_state();") == "paused")
        sql(name, f"SET synchronous_commit='{policy}'; INSERT INTO replica_demo VALUES ({amount});")
        ack = monotonic()
        assert standby("SELECT count(*) FROM replica_demo;") == str(amount - 1)
        standby("SELECT pg_wal_replay_resume();")
        until(lambda: standby("SELECT count(*) FROM replica_demo;") == str(amount))
        print(f"policy={policy} rows-at-ack={amount-1} after-apply={amount} "
              f"observed-lag-ms={(monotonic()-ack)*1000:.1f}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    experiments = (isolation, prepared, fencing, replication)
    parser.add_argument("case", choices=tuple(fn.__name__ for fn in experiments) + ("all",))
    case = parser.parse_args().case
    with postgres() as db:
        for experiment in experiments:
            if case in (experiment.__name__, "all"):
                experiment(db)
