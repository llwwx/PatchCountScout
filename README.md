# PatchCountScout

**Detect malformed unified hunks and risky patch paths before applying.**

![Actual fixture results](assets/demo.svg)

[中文说明](README.zh-CN.md) · [Input examples](examples/) · [Tests](tests/) · [License](LICENSE)

## Why

Read actual unified Git text patch; validate old/new line counts in each hunk against context, additions and deletions. Inspect diff header paths for absolute/parent traversal and flag unsupported quoted, binary or rename records for review.

## Quick start

Python 3.11+, no runtime dependencies, GPU, API keys, or network calls.

```bash
python -m pip install .
patchcountscout examples/clean.json
patchcountscout examples/flagged.json --json
```

Or run without installing: `python patchcountscout.py examples/clean.json`.

## Input contract

patch relative path; standard git diff --no-renames text, simple unquoted a/path b/path, unified hunk headers. Does not invoke git apply. See [clean](examples/clean.json) and [flagged](examples/flagged.json).
The analysis API returns a JSON-serializable report with `schema_version`, `ok`, `summary`, and `details`.

```python
import json
from pathlib import Path
from patchcountscout import analyze

path = Path("examples/clean.json")
result = analyze(json.loads(path.read_text(encoding="utf-8")), path.parent)
print(result["summary"])
```

## Real outputs (synthetic inputs)

### Clean fixture

```text
files: 1
hunks: 1
violations: 0
exit: 0
```
### Flagged fixture

```text
files: 1
hunks: 1
violations: 3
exit: 1
```


Exit codes: **0** means policy passed, **1** means valid input flagged a policy failure, **2** means invalid input.
Use `--json` for automation; reports are also committed in `examples/`.

## Limits

Only a strict subset of Git patches; quoting, binary and rename metadata intentionally flagged. Hunk count validity does not imply applicability; git apply --check still needed on target repository.

## Development

```bash
python -m unittest discover -s tests -v
python -m pip install build
python -m build
```

The workflow tests Linux, Windows, and macOS after installing a built wheel. See [CONTRIBUTING](CONTRIBUTING.md).
No remote services or physical devices are required. Licensed 0BSD.
