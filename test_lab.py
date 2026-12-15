import json
import sqlite3
import tempfile
import unittest
from contextlib import closing
from io import BytesIO
from pathlib import Path
from unittest.mock import patch

import lab


class Checks(unittest.TestCase):
    def test_recorded_run(self):
        data = json.loads((lab.ROOT/"qwen-run.json").read_text())
        groups = lab.model_replay(data)
        rows = [c for g in groups for c in g["cases"]]
        self.assertEqual(lab.Counter(c["status"] for c in rows),
                         {"Improved":4,"Regressed":1,"Stable":13,"Unresolved":6})
        self.assertEqual([r["id"] for r in rows if r["status"]=="Regressed"],["challenger-3"])
        data["fixture"] = "changed"
        with self.assertRaises(ValueError):
            lab.model_replay(data)

    def test_snapshot(self):
        self.assertEqual(lab.public_data(), (lab.ROOT/"results.js").read_text())

    def test_matrix(self):
        groups = lab.experiment()
        self.assertEqual(len(groups), 6)
        rows = [row for g in groups for row in g["cases"]]
        self.assertEqual(len({r["id"] for r in rows}), 24)
        self.assertEqual(lab.Counter(r["status"] for r in rows),
                         {"Improved":15,"Stable":6,"Regressed":2,"Unresolved":1})
        self.assertTrue(all(1 <= r["expected"]["line"] <= len(r["evidence"]) for r in rows))

    def test_wrong_citation_fails_even_with_correct_action(self):
        out = lab.experiment()[-1]["cases"][-1]["outputs"][1]
        self.assertEqual(out["checks"], {"action": True, "line": False})
        self.assertFalse(out["passed"])

    def test_no_match(self):
        self.assertEqual(lab.replay("", [], ["Missing"]), {"action":"review","line":0})

    def test_history(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"trial.db"
            for i in range(2):
                lab.record(path, "rules", lab.experiment())
            with closing(sqlite3.connect(path)) as db:
                self.assertEqual(db.execute("SELECT COUNT(*) FROM runs").fetchone()[0], 2)

    def test_non_local_tags(self):
        for name in ["cloud-model","http://example.invalid","foo/cloud","", "remote:cloud"]:
            with self.assertRaises(ValueError):
                lab.local_runner(name)

    @patch("lab.build_opener")
    def test_model_input(self, factory):
        call = factory.return_value.open
        call.return_value = BytesIO(b'{"done":true,"response":"{\\"action\\":\\"hold\\",\\"line\\":1}"}')
        r = lab.local_runner("example:1b")("Test", [("zero","hold")], ["zero"])
        self.assertEqual(r,dict(action="hold",line=1))
        req = call.call_args.args[0]
        self.assertEqual(req.full_url,"http://127.0.0.1:11434/api/generate")
        self.assertNotIn("expected",json.loads(req.data)["prompt"])

    @patch("lab.build_opener")
    def test_invalid_output(self, factory):
        infer = lab.local_runner("example")
        for response in ["unstructured", '{"action":"hold","line":true}',
                         '{"action":"hold","line":9}', '{"action":"send","line":1}']:
            factory.return_value.open.return_value = BytesIO(
                json.dumps(dict(done=True,response=response)).encode())
            self.assertEqual(infer("test",[("zero","hold")],["zero"])["action"],"invalid")
