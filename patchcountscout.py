"""Local-first project analysis and CLI."""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

__version__ = "0.1.0"


def num(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError("expected finite number")
    return float(value)


def integer(value, lo, hi):
    if isinstance(value, bool) or not isinstance(value, int) or not lo <= value <= hi:
        raise ValueError(f"expected integer between {lo} and {hi}")
    return value


def rows(data, key):
    value = data[key]
    if not isinstance(value, list) or any(not isinstance(row, dict) for row in value):
        raise ValueError(f"{key} must be a list of objects")
    return value


def report(ok, summary, details):
    return {"schema_version": 1, "ok": bool(ok), "summary": summary, "details": details}


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _constant(value):
    raise ValueError(f"invalid JSON constant: {value}")


PROJECT = "PatchCountScout"
TAGLINE = "Detect malformed unified hunks and risky patch paths before applying."


def analyze(data, base_dir):
    import re

    p = data["patch"]
    if (
        not isinstance(p, str)
        or not p
        or any(x in p for x in ("\\", ":"))
        or any(x in ("", ".", "..") for x in p.split("/"))
    ):
        raise ValueError("unsafe input path")
    base = base_dir.resolve()
    path = (base / p).resolve()
    if not path.is_relative_to(base) or path.stat().st_size > 5_000_000:
        raise ValueError("unsafe/large patch")
    issues = []
    hunks = []
    files = 0
    current = None
    file_seen = False

    def safe(s):
        if s == "/dev/null":
            return True
        if not s.startswith(("a/", "b/")):
            return False
        return all(x not in ("", ".", "..") for x in s[2:].split("/")) and not any(
            x in s for x in ("\\", ":", '"')
        )

    def close():
        nonlocal current
        if current is not None:
            if (
                current["old_seen"] != current["old_expected"]
                or current["new_seen"] != current["new_expected"]
            ):
                issues.append({"line": current["line"], "reason": "hunk_count"})
            hunks.append(current)
            current = None

    for i, line in enumerate(path.read_text(encoding="utf8").splitlines(), 1):
        if line.startswith("diff --git "):
            close()
            files += 1
            file_seen = True
            parts = line.split()
            if len(parts) != 4 or any(not safe(s) for s in parts[2:]):
                issues.append({"line": i, "reason": "unsafe_or_quoted_diff_path"})
        elif line.startswith("@@"):
            close()
            m = re.match(r"^@@ -[0-9]+(?:,([0-9]+))? \+[0-9]+(?:,([0-9]+))? @@(?:.*)$", line)
            if not m or not file_seen:
                issues.append({"line": i, "reason": "invalid_hunk_header"})
                continue
            current = {
                "line": i,
                "old_expected": int(m.group(1) or "1"),
                "new_expected": int(m.group(2) or "1"),
                "old_seen": 0,
                "new_seen": 0,
            }
        elif current is not None:
            if line.startswith("\\ No newline at end of file"):
                continue
            if line.startswith(" "):
                current["old_seen"] += 1
                current["new_seen"] += 1
            elif line.startswith("-"):
                current["old_seen"] += 1
            elif line.startswith("+"):
                current["new_seen"] += 1
            else:
                issues.append({"line": i, "reason": "invalid_hunk_line"})
        elif line.startswith(("--- ", "+++ ")):
            if not safe(line[4:]):
                issues.append({"line": i, "reason": "unsafe_file_header"})
        elif line.startswith(
            ("Binary files", "GIT binary patch", "rename from", "rename to", "copy from", "copy to")
        ):
            issues.append({"line": i, "reason": "unsupported_patch_metadata"})
    close()
    if not files or not hunks:
        issues.append({"reason": "no_text_hunks"})
    return report(
        not issues,
        {"files": files, "hunks": len(hunks), "violations": len(issues)},
        {"hunks": hunks, "violations": issues},
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description=TAGLINE)
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("input", type=Path, help="UTF-8 JSON input")
    parser.add_argument("--json", action="store_true", help="machine-readable JSON")
    ns = parser.parse_args(argv)
    try:
        data = json.loads(
            ns.input.read_text(encoding="utf-8"),
            object_pairs_hook=_object,
            parse_constant=_constant,
        )
        if not isinstance(data, dict):
            raise ValueError("input must be JSON object")
        result = analyze(data, ns.input.parent)
        rendered = json.dumps(result, ensure_ascii=True, allow_nan=False, indent=2)
    except (ValueError, KeyError, TypeError, OverflowError, OSError) as exc:
        print(f"input error: {exc}", file=sys.stderr)
        return 2
    if ns.json:
        print(rendered)
    else:
        print(f"{PROJECT}  |  {'PASS' if result['ok'] else 'REVIEW'}")
        for key, val in result["summary"].items():
            print(f"  {key:<26} {val}")
        print("  use --json for diagnostic details")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
