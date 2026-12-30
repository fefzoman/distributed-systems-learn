"""Classify loopback outcomes without contacting a remote endpoint."""
import argparse
import socket
from threading import Event, Thread


def run(mode):
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        address = listener.getsockname()
        if mode != "refused":
            listener.listen(1)
        else:
            listener.close()
        stop, changed = Event(), Event()

        def serve():
            listener.settimeout(2)
            conn, _ = listener.accept()
            with conn, conn.makefile("rb") as stream:
                conn.settimeout(2)
                if stream.read(5) == b"write":
                    changed.set()
                    if mode == "delay":
                        stop.wait()
                    if mode != "drop":
                        try:
                            conn.sendall(b"ok")
                        except BrokenPipeError:
                            pass

        thread = Thread(target=serve) if mode != "refused" else None
        if thread:
            thread.start()
        try:
            with socket.create_connection(address, timeout=1) as client:
                client.settimeout(.25)
                if mode != "before":
                    client.sendall(b"write")
                outcome = "reply" if client.recv(16) else "EOF"
        except ConnectionRefusedError:
            outcome = "refused"
        except TimeoutError:
            outcome = "timeout"
        finally:
            stop.set()
            if thread:
                thread.join(timeout=3)
        return outcome, changed.is_set()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("ok", "before", "delay", "drop", "refused"))
    outcome, changed = run(parser.parse_args().mode)
    print(f"client={outcome} server-effect={changed}")
