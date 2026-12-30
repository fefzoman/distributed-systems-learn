from concurrent.futures import CancelledError, ThreadPoolExecutor
from contextlib import redirect_stdout
from io import StringIO
from threading import Event
import unittest

from labs.admission import exercise
from labs.service import api
from labs.verify_output import inputs


class Admission(unittest.TestCase):
    def test_saturation_reverse_completion_and_drain_repeat(self):
        for _ in range(3):
            report = StringIO()
            with redirect_stdout(report):
                exercise()
            self.assertIn("committed=3 unresolved=1", report.getvalue())
            self.assertIn("committed=4 unresolved=0; completion order=2,5,6,1", report.getvalue())

    def test_inflight_waiter_does_not_steal_another_reply(self):
        release, waiting, started = Event(), Event(), Event()

        def execute(_key, value, *_):
            if value == 1:
                started.set()
                assert release.wait(5)
            return value

        with ThreadPoolExecutor(1) as waiter, api(execute) as submit:
            try:
                first = submit(*inputs()[0])

                def wait_first():
                    waiting.set()
                    return first.wait(5)

                result = waiter.submit(wait_first)
                self.assertTrue(waiting.wait(5) and started.wait(5))
                second = submit(*inputs()[1])
                self.assertEqual(second.wait(5), 2)
                with self.assertRaises(TimeoutError):
                    first.wait(0)
                self.assertFalse(first.result.cancel(), "running write cannot be cancelled")
            finally:
                release.set()
            self.assertEqual(result.result(5), 1)

    def test_failure_releases_running_and_queued_waiters(self):
        active = [Event(), Event()]
        release = Event()
        executed = []

        def execute(_key, value, *_):
            executed.append(value)
            if value <= 2:
                active[value - 1].set()
                assert release.wait(5)
            if value == 1:
                raise ValueError("injected worker failure")
            return value

        try:
            with self.assertRaisesRegex(RuntimeError, "driver failure"):
                with api(execute) as submit:
                    try:
                        pairs = inputs()
                        a, b = (submit(*pair) for pair in pairs[:2])
                        self.assertTrue(all(gate.wait(5) for gate in active))
                        waiting = submit(*pairs[2])
                        waiting.result.add_done_callback(lambda _: release.set())
                    except BaseException:
                        release.set()
                        raise
                    raise RuntimeError("driver failure")
            with self.assertRaises(CancelledError):
                waiting.wait(0)
            with self.assertRaisesRegex(ValueError, "injected worker failure"):
                a.wait(0)
            self.assertEqual(b.wait(0), 2)
            self.assertCountEqual(executed, [1, 2])
        finally:
            release.set()

    def test_invalid_payload_never_reaches_worker(self):
        called = []
        def execute(*args):
            called.append(args)
        with api(execute) as submit:
            key, _ = inputs()[0]
            with self.assertRaisesRegex(RuntimeError, "400"):
                submit(key, True)
        self.assertEqual(called, [])
