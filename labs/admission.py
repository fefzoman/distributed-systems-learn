"""Deterministic fault schedule against real loopback HTTP; no database needed."""
from concurrent.futures import CancelledError
from threading import Event

if __package__:
    from .service import Expired, Refused, api
    from .verify_output import inputs
else:
    from service import Expired, Refused, api
    from verify_output import inputs


def exercise():
    expected = inputs()
    started = [Event(), Event()]
    release = [Event(), Event()]
    effects = []
    now = [0]

    def execute(key, value, *_):
        if value <= 2:
            started[value - 1].set()
            assert release[value - 1].wait(5), "worker gate was not released"
        effects.append((key, value))
        return f"accepted:{value}"

    with api(execute, clock=lambda: now[0]) as submit:
        try:
            a, b = (submit(*pair) for pair in expected[:2])
            assert all(gate.wait(5) for gate in started)
            queued = [submit(*pair, budget=1 if pair == expected[2] else 40)
                      for pair in expected[2:6]]
            tickets = [a, b, *queued]
            assert len({ticket.ident for ticket in tickets}) == 6
            try:
                submit(*expected[6])
            except Refused:
                refused = 1
            else:
                raise AssertionError("seventh offer did not receive HTTP 503")
            assert queued[1].result.cancel()
            now[0] = 1
            release[1].set()
            assert b.wait(5) == "accepted:2"
            assert not a.result.done(), "first attempt must still be in flight"
            for ticket, error in zip(queued[:2], (Expired, CancelledError)):
                try:
                    ticket.wait(5)
                except error:
                    pass
                else:
                    raise AssertionError(f"expected {error.__name__}")
            assert [ticket.wait(5) for ticket in queued[2:]] == ["accepted:5", "accepted:6"]
            assert effects == [expected[i] for i in (1, 4, 5)]
            print("checkpoint: offered=7 admitted=6 refused=1 cancelled=1 expired=1 "
                  "committed=3 unresolved=1")
            release[0].set()
            assert a.wait(5) == "accepted:1"
            assert effects == [expected[i] for i in (1, 4, 5, 0)]
            assert 7 == len(tickets) + refused and len(tickets) == 1 + 1 + len(effects)
        finally:
            for gate in release:
                gate.set()
    print("drained: offered=7 admitted=6 refused=1 cancelled=1 expired=1 "
          "committed=4 unresolved=0; completion order=2,5,6,1")


if __name__ == "__main__":
    exercise()
