"""Independent evidence: compare source multiplicities and values, not totals alone."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path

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


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    parser.add_argument("--records", action="store_true")
    args = parser.parse_args()
    if args.records:
        result = check_records(args.path)
    else:
        result = reconcile(inputs(), objects(args.path))
    print(result)
    raise SystemExit(int(any(result.values())))
