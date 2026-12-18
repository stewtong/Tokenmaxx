import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from tokenmaxx import exports, quick


class QuickTests(unittest.TestCase):
    def test_pair_validation(self):
        for change in ["", "1,-1,1,1,1,5,6", "1,0,1,1,1,5,6",
                       "1,1,NaN,1,1,5,6", "1,1,1,2,1,5,6", "1,1,1,1,1,0,6",
                       "1,1,1,1,1,5,6\n1,2,1,1,1,5,6"]:
            with self.assertRaises(ValueError):
                quick.read_pairs(io.StringIO(quick.HEADER + "\n" + change))

    def test_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            def run(*args):
                return subprocess.run([sys.executable, "-B", "-m", "tokenmaxx",
                                       *args, "--no-open", "--out", tmp],
                                      text=True, capture_output=True)
            sample = run("cup")
            self.assertEqual(sample.returncode, 0, sample.stderr)
            self.assertIn("40.0% less", sample.stdout)
            template = root / "sample/pairs.csv"
            template.write_text(quick.HEADER + "\nprivate-id,2,1,1,0,1,2\n2,2,1,0,1,1,2")
            self.assertEqual(run("cup").returncode, 0)
            result = run("cup", template, "--baseline", "<tag>")
            self.assertEqual(result.returncode, 0, result.stderr)
            view = root / "comparison/index.html"
            html = view.read_text()
            self.assertIn("1 lost pass and 1 new pass", html)
            self.assertIn("50.0% less", html)
            self.assertIn("&lt;tag&gt;", html)
            self.assertNotIn("private-id", html)
            template.write_text("invalid")
            self.assertNotEqual(run("cup", template).returncode, 0)
            self.assertEqual(view.read_text(), html)

    def test_preview(self):
        from tools.release import collect, PREVIEW
        self.assertTrue(collect()[PREVIEW].startswith(b"\x89PNG"))

    def test_exports(self):
        stamp = "2026-02-01T01:00:00Z"
        message = dict(type="assistant", timestamp=stamp, message=dict(
            id="private", model="Example", content="discard", usage=dict(
                input_tokens=5, cache_creation_input_tokens=2, cache_read_input_tokens=3, output_tokens=8)))
        records = exports.normalize(io.StringIO((json.dumps(message)+"\n")*2), "claude")
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0][4:7], [10, 3, 8])
        self.assertNotIn("private", str(records))
        self.assertNotIn("discard", str(records))
        data = {"messages": [{"info": dict(role="assistant", id="test", modelID="model",
                tokens=dict(input=5, output=7, reasoning=1, cache=dict(read=3, write=2)),
                time=dict(created=1700000000000), cost=0.012)}]}
        row = exports.normalize(io.StringIO(json.dumps(data)), "opencode")[0]
        self.assertEqual(row[4:7], [10, 3, 8])
        self.assertEqual(row[10:], [12000000, 1])
        for kind, text in [
            ("cursor", "Date,Model,Input (w/ Cache Write),Input (w/o Cache Write),Cache Read,Output Tokens,Cost\n"+stamp+",Model,2,5,3,8,Included"),
            ("csv", "timestamp,model,input,cached,output\n"+stamp+",Model,10,3,8")]:
            row = exports.normalize(io.StringIO(text), kind)[0]
            self.assertEqual(row[4:7], [10, 3, 8])
            self.assertEqual(row[10:], [None, 0])
        with self.assertRaises(ValueError):
            exports.normalize(io.StringIO("timestamp,model,input,cached,output\n"+stamp+",M,1,2,3"), "csv")
