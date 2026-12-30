"""Independent evidence: compare source multiplicities and values, not totals alone."""
import argparse
from collections import Counter
import csv
from datetime import datetime, timedelta
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]


def inputs():
    with (ROOT / "fixtures/inputs.csv").open(newline="") as handle:
        return [(row["opportunity"], int(row["amount"])) for row in csv.DictReader(handle)]


def reconcile(expected, actual):
    wanted, observed = Counter(expected), Counter(actual)
    return {"missing": list((wanted - observed).elements()),
            "unexpected": list((observed - wanted).elements())}


def objects(directory):
    actual = []
    for path in sorted(directory.glob("*.json")):
        value = json.loads(path.read_text())
        if (not isinstance(value, list) or len(value) != 2 or not isinstance(value[0], str)
                or type(value[1]) is not int or path.name != value[0].replace(":", "") + ".json"):
            raise ValueError(f"Invalid object: {path.name}")
        actual.append(tuple(value))
    return actual


def check_records(path):
    raw = path.read_bytes().split(b"\n")
    if raw[-1] == b"":
        raw.pop()
    return reconcile([b"101", b"102", b"103"], raw)


def record_observation(path, source, scheduled_utc, attempt_id, observed_utc, seen_key=None):
    """Adapt a byte verdict and separate observer metadata to exchange format v1."""
    def utc(value):
        if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(\.[0-9]{1,6})?Z", value):
            raise ValueError("expected ISO UTC timestamp ending in Z")
        return datetime.fromisoformat(value[:-1] + "+00:00")

    start = utc(scheduled_utc)
    if not source or not attempt_id or start.minute % 10 or start.second or start.microsecond:
        raise ValueError("expected source, attempt ID and a ten-minute boundary")
    observed = utc(observed_utc) if observed_utc is not None else None
    seen_start = utc(seen_key[1]) if seen_key else None
    valid = not any(check_records(path).values())
    if observed is None:
        verdict = "unknown"
    elif observed < start:
        verdict = "early"
    elif observed - start >= timedelta(seconds=600):
        verdict = "late"
    elif seen_key is None:
        verdict = "unknown"
    elif seen_key[0] != source:
        verdict = "wrong-source"
    elif seen_start != start:
        verdict = "wrong-interval"
    else:
        verdict = "good" if valid else "invalid"
    return dict(schema_version=1, source=source, scheduled_utc=scheduled_utc,
                attempt_id=attempt_id, observed_utc=observed_utc,
                body_verdict="valid" if valid else "invalid", delivery_verdict=verdict)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    parser.add_argument("--records", action="store_true")
    parser.add_argument("--observation", nargs=4,
                        metavar=("SOURCE", "SCHEDULED_UTC", "ATTEMPT_ID", "OBSERVED_UTC"))
    parser.add_argument("--seen-key", nargs=2, metavar=("SOURCE", "SCHEDULED_UTC"))
    args = parser.parse_args()
    if args.seen_key is not None and args.observation is None:
        parser.error("--seen-key requires --observation")
    if args.observation is not None:
        if not args.records:
            parser.error("--observation requires --records")
        source, scheduled, attempt_id, observed = args.observation
        try:
            report = record_observation(args.path, source, scheduled, attempt_id,
                                        None if observed == "null" else observed, args.seen_key)
        except ValueError as exc:
            parser.error(str(exc))
        print(json.dumps(report, indent=2))
        raise SystemExit(int(report["delivery_verdict"] != "good"))
    if args.records:
        result = check_records(args.path)
    else:
        result = reconcile(inputs(), objects(args.path))
    print(result)
    raise SystemExit(int(any(result.values())))
