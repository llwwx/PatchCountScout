<div align="center">

<img src="assets/banner.svg" alt="PatchCountScout · Counts match. Paths disagree." width="100%">

**English** · [简体中文](README.zh-CN.md) · [Actions](https://github.com/llwwx/PatchCountScout/actions/workflows/ci.yml)

</div>

**Catch mismatched paths, incorrect hunk sizes and impossible file creations before applying a Git patch.**

[Quick start](#quick-start) · [Integration](#integration) · [Input and output](#input-and-output) · [CLI reference](#cli-reference) · [Development](#development)

## One-minute demo

The [patch](examples/mismatch.patch) declares `b/site.txt` but switches to `b/other.txt` on line 3. Check it before sending it to a reviewer. No patch is applied.

From the checkout with Python 3.11 or later

```bash
python patchcountscout.py examples/mismatch.json --json
```

[Input](examples/mismatch.json) → [Full report](examples/mismatch.report.json) · `REVIEW` · exit `1`.

<details>
<summary>Inspect the JSON example</summary>

Input

```json
{"patch":"mismatch.patch"}
```

Reported `summary`

```json
{"files":1,"hunks":1,"violations":1}
```

</details>

<img src="assets/concept.svg" alt="Line 3 points at b/other.txt. The diff header names b/site.txt. Both sides of the hunk still contain exactly one line." width="100%">

> Compare line 3 with the destination on line 1. Regenerate the patch from the intended paths before running `git apply --check`.

## Reading a file-level finding

Each `diff --git` block needs one `---` marker followed by one `+++` marker and at least one nonempty text hunk. A path mismatch in `details.violations` includes `expected`, `actual` and a one-based `line`.

For a creation, `--- /dev/null` means every hunk must declare and consume zero old lines. For a deletion, `+++ /dev/null` requires zero new lines. Context counts on both sides. Even a balanced `@@ -1 +1 @@` replacement is invalid in either case. `null_side_content` identifies the hunk and side. If present, `new file mode` or `deleted file mode` must precede the markers and agree with the null side. An ordinary edit can still insert or remove lines without using `/dev/null`.

Header-like additions and deletions inside a hunk still count as content. Export with `git diff --no-renames`. Quoted paths, binary changes and metadata-only files need separate review. This check cannot tell whether a target checkout still matches the context.

## Why PatchCountScout?

- A copied patch loses a line.
- A hunk reports the wrong size.
- A path leaves the intended tree.

## How it works

Read actual unified Git text patch; validate old/new line counts in each hunk against context, additions and deletions. Inspect diff header paths for absolute/parent traversal and flag unsupported quoted, binary or rename records for review.

## Quick start

Run the script directly from the checkout with **Python 3.11+**. The runtime uses only the standard library.

```bash
python patchcountscout.py examples/clean.json
python -m pip install .
patchcountscout examples/clean.json --json
```

The next command intentionally exits with code 1. Inspect the report to see why the example needs review.

```bash
patchcountscout examples/flagged.json
```

<img src="assets/demo.svg" alt="PatchCountScout terminal runs, clean.json exits 0 and flagged.json exits 1" width="100%">

## Integration

### A single change that triggers review

Modify the passing example in memory. The original file stays intact.

```python
import json
from pathlib import Path
from patchcountscout import analyze

path = Path("examples/clean.json")
payload = json.loads(path.read_text(encoding="utf-8"))
assert analyze(payload, path.parent)["ok"]
payload["patch"] = "invalid.patch"
report = analyze(payload, path.parent)
assert not report["ok"]
print(report["summary"])
```

Expected summary

```json
{
  "files": 1,
  "hunks": 1,
  "violations": 3
}
```

### CI check

After installation, use a passing fixture for the job and save the JSON for inspection. Replace the path with your input to enforce the same check.

```bash
patchcountscout examples/clean.json --json > report.json
```

## Input and output

patch relative path; standard git diff --no-renames text, simple unquoted a/path b/path, unified hunk headers. Does not invoke git apply.

The table describes [clean.json](examples/clean.json) and [flagged.json](examples/flagged.json). Counts in parentheses give collection sizes. A dash marks an omitted field.

| Input field | clean | flagged |
| --- | --- | --- |
| `patch` | `valid.patch` | `invalid.patch` |

The report contains `schema_version`, a boolean `ok`, measures in `summary` and supporting evidence in `details`.

| Summary field | clean | flagged |
| --- | --- | --- |
| `files` | `1` | `1` |
| `hunks` | `1` | `1` |
| `violations` | `0` | `3` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## CLI reference

```text
patchcountscout [-h] [--version] [--json] input
```

Use `--json` for structured output, `--version` for the installed version and `-h` for help.

| Exit | Meaning |
| ---: | --- |
| 0 | The input passed the configured check. |
| 1 | A valid input needs review. Inspect `details`. |
| 2 | Usage or input error. Read stderr before retrying. |

## Scope and limits

Only a strict subset of Git patches; quoting, binary and rename metadata intentionally flagged. Hunk count validity does not imply applicability; git apply --check still needed on target repository.

## Development

<img src="assets/badges.svg" alt="Python 3.11+, standard library, v0.1.0, 0BSD" width="490">

The [workflow](.github/workflows/ci.yml) checks Python 3.11 and 3.12 on Linux, Windows and macOS. In a fresh environment, run these commands from the repository root in Bash.

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[Tests](tests/) · [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

## License

[Zero-Clause BSD (0BSD)](LICENSE)
