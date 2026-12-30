from collections import Counter
import json
from html.parser import HTMLParser
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from urllib.parse import urlsplit

from labs.ambiguity import run
from labs.models import MODELS
from labs.network import run as network
from labs.verify_output import check_records, inputs, objects, reconcile, record_observation
from scripts.build import ROOT, modules


class Ambiguity(unittest.TestCase):
    def test_same_observation_different_effect(self):
        before, after = run("before", False), run("after", False)
        self.assertEqual(before[:2], after[:2])
        self.assertEqual(before[-1], "independent effects=1")
        self.assertEqual(after[-1], "independent effects=2")
        self.assertEqual(run("after", True)[-1], "independent effects=1")
        self.assertEqual(run("none", False), ["attempt=1 accepted", "independent effects=1"])


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.tags = []
        self.feed(path.read_text())

    def handle_starttag(self, name, attrs):
        self.tags.append((name, dict(attrs)))


class Course(unittest.TestCase):
    def test_coverage_links_and_order(self):
        rows = modules()
        ids = [f"DS{i:02}" for i in range(1, 23)]
        self.assertEqual([row[0] for row in rows], ids)
        self.assertEqual({file.stem for file in (ROOT / "lessons").glob("*.html")}, set(ids))
        self.assertEqual([key for key, week, *_ in rows if week == "+"], ["DS07", "DS08", "DS09", "DS12"])
        self.assertEqual([key for key, week, *_ in rows if week == "9"], ids[:6] + ["DS16"])
        rendered = ROOT / "index.html"
        page = Page(rendered)
        attributes = dict((a["id"], a) for _, a in page.tags if "id" in a)
        counts = Counter(a["id"] for _, a in page.tags if "id" in a)
        self.assertEqual(set(counts.values()), {1})
        anchors = [a for tag, a in page.tags if tag == "a"]
        self.assertIn("../c-learn/lessons/29-file-records.html#record-contract",
                      [a.get("href") for a in anchors])
        self.assertCountEqual(
            [a["href"] for a in anchors
             if a.get("href", "").startswith(("../perfomance-learn/", "../performance-learn/"))],
            [f"../{name}/index.html#PERF{i}" for name in ("perfomance-learn", "performance-learn")
             for i in range(14, 20)],
        )
        self.assertNotIn("C-lern", rendered.read_text())
        for i, (key, week, _, _) in enumerate(rows):
            with self.subTest(lesson=key):
                self.assertEqual(attributes[key]["data-week"], week)
                lesson = (ROOT / "lessons" / f"{key}.html").read_text()
                for suffix in ("-mechanism", "-lab", "-assess"):
                    if i == 0 and suffix == "-mechanism":
                        suffix = "-boundaries"
                    self.assertIn(key + suffix, attributes)
                self.assertIn("Worked answer", lesson)
                self.assertEqual('class="intensive"' in lesson, week != "+")
                self.assertTrue(any(a.get("href") == "#" + key for a in anchors))
        links = [(tag, a, a.get("href", a.get("src"))) for tag, a in page.tags]
        self.assertEqual([a["href"] for a in anchors if a.get("rel") == "next"], ["#" + v for v in ids[1:]])
        self.assertEqual([a["href"] for a in anchors if a.get("rel") == "prev"], ["#" + v for v in ids[:-1]])
        for _, attrs, target in links:
            if not target:
                continue
            location = urlsplit(target)
            if location.scheme:
                self.assertEqual(location.scheme, "https")
                continue
            file = ROOT / location.path if location.path else ROOT / "index.html"
            with self.subTest(target=target):
                if "data-sibling" in attrs and not (ROOT / Path(*Path(location.path).parts[:2])).is_dir():
                    self.skipTest("optional sibling not present")
                self.assertTrue(file.is_file(), target)
                if location.fragment:
                    other = attributes if file == ROOT / "index.html" else {
                        a.get("id") for _, a in Page(file).tags
                    }
                    self.assertIn(location.fragment, other, target)

    def test_fixture_contract_and_multiplicities(self):
        fixture = ROOT / "fixtures"
        self.assertFalse(any(check_records(fixture / "records.txt").values()))
        self.assertEqual(check_records(fixture / "records-bad.txt"),
                         {"missing": [b"103"], "unexpected": [b"102"]})
        wanted = inputs()
        self.assertEqual(len({k for k, _ in wanted}), 10)
        self.assertEqual([amount for _, amount in wanted], list(range(1, 11)))
        self.assertEqual(sum(amount for _, amount in wanted), 55)
        swapped = [(wanted[0][0], 2), (wanted[1][0], 1), *wanted[2:]]
        self.assertEqual(len(reconcile(wanted, swapped)["missing"]), 2)
        self.assertEqual(reconcile(wanted, wanted + [wanted[0]])["unexpected"], [wanted[0]])

    def test_mutated_fixture_fails_cli_and_boolean_is_not_amount(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "records.txt"
            path.write_bytes((ROOT / "fixtures/records.txt").read_bytes().replace(b"103", b"102"))
            run = subprocess.run([sys.executable, "labs/verify_output.py", "--records", str(path)],
                                 cwd=ROOT, capture_output=True, text=True, timeout=5)
            self.assertEqual(run.returncode, 1)
            self.assertIn("'missing': [b'103']", run.stdout)
            key, _ = inputs()[0]
            object_file = Path(folder) / (key.replace(":", "") + ".json")
            object_file.write_text(f'["{key}", true]')
            with self.assertRaises(ValueError):
                objects(Path(folder))

    def test_loopback_outcomes(self):
        self.assertEqual([network(mode) for mode in ("ok", "before", "delay", "drop", "refused")],
                         [("reply", True), ("timeout", False), ("timeout", True),
                          ("EOF", True), ("refused", False)])

    def test_record_contract_and_independent_window(self):
        start = "2026-01-01T12:00:00Z"
        key = ("inventory", start)
        observations = [(None, "unknown"), ("2026-01-01T11:59:59Z", "early"),
                        (start, "good"), ("2026-01-01T12:09:59.999999Z", "good"),
                        ("2026-01-01T12:10:00Z", "late")]
        with TemporaryDirectory() as folder:
            path = Path(folder) / "body"
            for body in (b"103\n101\n102", b"102\n103\n101\n"):
                path.write_bytes(body)
                for observed, verdict in observations:
                    report = record_observation(path, *key, "example-2", observed, key)
                    self.assertEqual(report["body_verdict"], "valid")
                    self.assertEqual(report["delivery_verdict"], verdict)
                self.assertEqual(record_observation(path, "inventory", start, "example-2", None),
                                 json.loads((ROOT / "fixtures/observation-v1.json").read_text()))
                for seen, verdict in ((None, "unknown"), (("prices", start), "wrong-source"),
                                      (("inventory", "2026-01-01T11:50:00Z"), "wrong-interval")):
                    self.assertEqual(record_observation(
                        path, *key, "a", start, seen)["delivery_verdict"], verdict)
            for body in (b"101\r\n102\r\n103\r\n", b"101\n102\n103\x00", b"101\n102\n",
                         b"101\n102\n102\n", b"101\n102\n103\n104", b"101\n102\n103\n\n"):
                with self.subTest(body=body):
                    path.write_bytes(body)
                    self.assertTrue(any(check_records(path).values()))
                    self.assertEqual(record_observation(
                        path, *key, "a", start, key)["delivery_verdict"], "invalid")
            with self.assertRaises(ValueError):
                record_observation(path, "inventory", "2026-01-01T12:01:00Z", "a", None)

    def test_object_cli_detects_swapped_amounts_at_same_count_and_sum(self):
        with TemporaryDirectory() as folder:
            wanted = inputs()
            files = [Path(folder) / (key.replace(":", "") + ".json") for key, _ in wanted]
            def write(pairs):
                for file, pair in zip(files, pairs):
                    file.write_text(json.dumps(pair))
            def verify():
                return subprocess.run([sys.executable, "labs/verify_output.py", folder],
                                      cwd=ROOT, capture_output=True, text=True, timeout=5)

            mutated = [(wanted[0][0], 2), (wanted[1][0], 1), *wanted[2:]]
            self.assertEqual(sum(v for _, v in mutated), 55)
            self.assertEqual(len(mutated), 10)
            write(mutated)
            negative = verify()
            self.assertEqual(negative.returncode, 1)
            self.assertIn(str(wanted[0]), negative.stdout)
            self.assertIn(str(mutated[0]), negative.stdout)
            write(wanted)
            self.assertEqual(verify().returncode, 0)

    def test_models_have_discriminating_evidence(self):
        observations = {
            "clocks": ("logical=5->6", "logical=5->3"),
            "replica": ("writer=wait returning-reader=wait newcomer=1", "writer=1 returning-reader=1"),
            "partition": ("B-read=unavailable", "B-read=1"),
            "replication": ("gap=2ms", "gap=7ms"),
            "shards": ("[4, 3, 3]", "[9, 1]"),
            "quorums": ("minimum-intersection=1", "minimum-intersection=0"),
            "raft": ("term2-committed=y", "term2-committed=x,y"),
            "lease": ("stored=B", "stored=A late"),
            "saga": ("final=10 effects=2", "final=11 effects=3"),
            "delivery": ("redelivered=True next=42 effects=1", "redelivered=False next=42 effects=0"),
            "retries": ("elapsed=90ms", "elapsed=114ms"),
            "pressure": ("refused=7 cancelled=1", "refused=0 cancelled=4"),
            "breaker": ("healthy-served=5/5", "healthy-served=3/5"),
            "cascade": ("leaf-attempts=12 capacity=60 excess=0", "leaf-attempts=324 capacity=60 excess=264"),
        }
        self.assertEqual(set(observations), set(MODELS))
        self.assertIn("balanced-cost=[4, 102, 3]", MODELS["shards"](True))
        for name, (control, fault) in observations.items():
            with self.subTest(model=name):
                self.assertIn(control, MODELS[name](False))
                self.assertIn(fault, MODELS[name](True))
                self.assertIn(control, MODELS[name](False))
