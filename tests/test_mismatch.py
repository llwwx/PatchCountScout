"""Regression cases for mismatch."""

import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

import patchcountscout as tool

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def load(name="mismatch"):
    return json.loads((EXAMPLES / (name + ".json")).read_text(encoding="utf8"))


def check(**changes):
    return tool.analyze({**load(), **changes}, EXAMPLES)


class MismatchTest(unittest.TestCase):
    def test_example_and_cli(self):
        payload = load()
        expected = load("mismatch.report")
        self.assertEqual(tool.analyze(payload, EXAMPLES), expected)
        self.assertEqual(payload, load())
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertEqual(tool.main([str(EXAMPLES / "mismatch.json"), "--json"]), 1)
        self.assertEqual(json.loads(output.getvalue()), expected)

    def test_unrepresentable_input(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "input.json"
            for invalid in ("1e999", "[" * 10000 + "0" + "]" * 10000):
                path.write_text(
                    json.dumps(load())[:-1] + ', "extra":' + invalid + "}", encoding="utf8"
                )
                stderr, stdout = io.StringIO(), io.StringIO()
                with redirect_stdout(stdout), redirect_stderr(stderr):
                    self.assertEqual(tool.main([str(path), "--json"]), 2)
                self.assertFalse(stdout.getvalue())
                self.assertIn("input error:", stderr.getvalue())

    def parse(self, text):
        with TemporaryDirectory() as d:
            path = Path(d) / "changes.patch"
            path.write_text(text, encoding="utf8")
            return tool.analyze({"patch": path.name}, path.parent)

    def test_location(self):
        self.assertEqual(
            check()["details"]["violations"],
            [
                {
                    "line": 3,
                    "reason": "header_path_mismatch",
                    "expected": "b/site.txt",
                    "actual": "b/other.txt",
                }
            ],
        )

    def test_empty_file_followed_by_good_change(self):
        result = self.parse(
            "diff --git a/x b/x\n--- a/x\n+++ b/x\n"
            + (EXAMPLES / "valid.patch").read_text(encoding="utf8")
        )
        self.assertEqual(
            result["details"]["violations"], [{"line": 1, "reason": "file_without_hunks"}]
        )

    def test_null_side_and_header_like_content(self):
        for markers, body in [
            ("--- /dev/null\n+++ b/x", "@@ -0,0 +1 @@\n+++ added"),
            ("--- a/x\n+++ /dev/null", "@@ -1 +0,0 @@\n--- removed"),
            ("--- a/x\n+++ b/x", "@@ -1 +1 @@\n--- old\n+++ new"),
        ]:
            with self.subTest(markers=markers):
                self.assertTrue(self.parse(f"diff --git a/x b/x\n{markers}\n{body}\n")["ok"])

    def test_header_integrity(self):
        for headers, issue in [
            ("--- /dev/null\n+++ /dev/null", "two_null_paths"),
            ("+++ b/x\n--- a/x", "file_header_order"),
            ("--- a/x", "file_header_order"),
        ]:
            result = self.parse(f"diff --git a/x b/x\n{headers}\n@@ -1 +1 @@\n-a\n+b\n")
            self.assertEqual(result["details"]["violations"][0]["reason"], issue)
