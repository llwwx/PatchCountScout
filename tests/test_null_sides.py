"""A file creation or deletion must agree with the text of every hunk."""

import io
import json
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

from patchcountscout import analyze, main

CREATE = "new file mode 100644\n--- /dev/null\n+++ b/x\n"
DELETE = "deleted file mode 100644\n--- a/x\n+++ /dev/null\n"
EDIT = "--- a/x\n+++ b/x\n"
ADD = "@@ -0,0 +1 @@\n+new\n"
REMOVE = "@@ -1 +0,0 @@\n-old\n"
REPLACE = "@@ -1 +1 @@\n-old\n+new\n"


def patch(headers, body):
    return "diff --git a/x b/x\n" + headers + body


class NullSideTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.source = self.root / "diff.patch"
        self.data = {"patch": self.source.name}

    def findings(self, text):
        self.source.write_text(text, encoding="utf8")
        return analyze(self.data, self.root)["details"]["violations"]

    def test_replacement_counts_balance_but_the_file_does_not_exist(self):
        manifest = self.root / "manifest.json"
        manifest.write_text(json.dumps(self.data), encoding="utf8")
        for headers, side in [(CREATE, "old"), (DELETE, "new")]:
            with self.subTest(side=side):
                self.source.write_text(patch(headers, REPLACE), encoding="utf8")
                output = io.StringIO()
                with redirect_stdout(output):
                    self.assertEqual(main([str(manifest), "--json"]), 1)
                self.assertEqual(
                    json.loads(output.getvalue())["details"]["violations"],
                    [{"line": 5, "reason": "null_side_content", "side": side}],
                )

    def test_every_hunk_is_checked_even_without_an_explicit_mode(self):
        for headers, first, side in [(CREATE, ADD, "old"), (DELETE, REMOVE, "new")]:
            context = "@@ -2,2 +2,2 @@\n shared\n-before\n+after\n"
            text = patch(headers.split("\n", 1)[1], first + REPLACE + context)
            self.assertEqual(
                self.findings(text),
                [{"line": n, "reason": "null_side_content", "side": side} for n in (6, 9)],
            )

    def test_null_side_declared_or_observed(self):
        for body in ("@@ -1 +1 @@\n+new\n", "@@ -0,0 +1 @@\n-old\n+new\n"):
            reasons = [item["reason"] for item in self.findings(patch(CREATE, body))]
            self.assertEqual(reasons, ["hunk_count", "null_side_content"])
        self.assertEqual(
            self.findings(patch(CREATE, "@@ -0,0 +0,0 @@\n"))[0]["reason"], "empty_hunk"
        )

    def test_mode_requires_the_corresponding_marker(self):
        for mode, body, line, wrong in [
            ("new", ADD, 3, "a/x"),
            ("deleted", REMOVE, 4, "b/x"),
        ]:
            findings = self.findings(patch(f"{mode} file mode 100755\n" + EDIT, body))
            self.assertEqual(
                findings,
                [
                    {
                        "line": line,
                        "reason": "file_mode_mismatch",
                        "expected": "/dev/null",
                        "actual": wrong,
                    }
                ],
            )
        reversed_mode = CREATE.replace("new file mode", "deleted file mode")
        self.assertEqual(
            self.findings(patch(reversed_mode, ADD))[0]["reason"], "file_mode_mismatch"
        )

    def test_repeated_conflicting_or_malformed_mode(self):
        for prefix in ["new file mode 100644", "deleted file mode 100644", "new file mode 999999"]:
            findings = self.findings(patch(prefix + "\n" + CREATE, ADD))
            self.assertIn("invalid_file_mode", {x["reason"] for x in findings})

    def test_files_reset_the_mode_and_allow_ordinary_zero_counts(self):
        create = patch(CREATE, "@@ -0,0 +1,2 @@\n+++ b/x\n+deleted file mode 100644\n")
        delete = patch(DELETE, "@@ -1 +0,0 @@\n--- /dev/null\n")
        edit = patch(EDIT, ADD + REMOVE + REPLACE)
        self.assertEqual(self.findings(create + edit + delete + edit), [])
