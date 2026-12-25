import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from patchcountscout import analyze


@unittest.skipUnless(shutil.which("git"), "git not installed")
class GitPatchTest(unittest.TestCase):
    def test_real_diff(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)

            def git(*args):
                return subprocess.run(
                    ["git", "-C", d, *args], capture_output=True, check=True
                ).stdout

            git("init")
            f = p / "x.txt"
            f.write_text("first\nsecond\n", encoding="utf8")
            git("add", "x.txt")
            f.write_text("first\nchanged\nthird\n", encoding="utf8")
            (p / "test.patch").write_bytes(git("diff", "--no-renames"))
            self.assertTrue(analyze({"patch": "test.patch"}, p)["ok"])
