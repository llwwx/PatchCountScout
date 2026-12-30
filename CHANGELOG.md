# Changelog

## Unreleased

- Check creation and deletion markers against file modes and every hunk, including context lines.
- Match file headers to each diff and flag missing text hunks.
- Reject JSON numeric overflow and excessive nesting with exit code 2.

## 0.1.0
- Initial release: domain analysis, CLI, deterministic examples and cross-platform CI.
