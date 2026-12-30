<div align="center">

<img src="assets/banner.zh-CN.svg" alt="PatchCountScout · 行数对了，目标文件却变了" width="100%">

[English](README.md) · **简体中文** · [持续集成](https://github.com/llwwx/PatchCountScout/actions/workflows/ci.yml)

</div>

**应用 Git 补丁前找出错配路径、错误分块行数和与新建或删除模式矛盾的内容。**

[快速开始](#快速开始) · [集成示例](#集成示例) · [输入与输出](#输入与输出) · [命令行参考](#命令行参考) · [开发验证](#开发验证)

## 一分钟试跑

[样例补丁](examples/mismatch.patch) 声明目标为 `b/site.txt`，第 3 行却改为 `b/other.txt`。送审前即可发现问题，整个过程不会应用补丁。

在仓库根目录用 Python 3.11 或更高版本运行

```bash
python patchcountscout.py examples/mismatch.json --json
```

[输入](examples/mismatch.json) → [完整报告](examples/mismatch.report.json)，`REVIEW`，退出码 `1`。

<details>
<summary>查看 JSON 示例</summary>

输入

```json
{"patch":"mismatch.patch"}
```

报告中的 `summary`

```json
{"files":1,"hunks":1,"violations":1}
```

</details>

<img src="assets/concept.zh-CN.svg" alt="第 3 行改指 b/other.txt，文件头声明的却是 b/site.txt。分块两侧的行数依然都为 1。" width="100%">

> 把第 3 行与第 1 行的目标路径对照。按正确路径重新导出后，再运行 `git apply --check`。

## 如何定位文件头问题

每个 `diff --git` 块应依次包含一个 `---`、一个 `+++` 文件头，以及至少一个非空文本分块。路径错配时，`details.violations` 会给出 `expected`、`actual` 及从 1 开始的行号 `line`。

新建文件用 `--- /dev/null`，每个分块声明和实际使用的旧行数都应为零。删除文件用 `+++ /dev/null`，新行数则应为零。上下文行在两侧都计数。因此，即使 `@@ -1 +1 @@` 的替换行数相符，也不能用于新建或删除文件。`null_side_content` 标明出错的分块及对应侧。若写有 `new file mode` 或 `deleted file mode`，它必须出现在两个文件头之前，且与 `/dev/null` 所在侧一致。普通修改中的纯插入或纯删除仍可使用正常路径。

块内形似文件头的增删行仍计为正文。建议用 `git diff --no-renames` 导出。带引号路径、二进制变更和纯元数据变更需另行复核。工具无法判断目标工作区当前是否仍匹配补丁上下文。

## 为什么用 PatchCountScout

- 复制补丁时丢行。
- 分块头中的行数不符。
- 补丁路径超出目标树。

## 工作原理

逐个读取统一差异中的文本分块，根据上下文行、删除行和新增行重算旧版与新版行数。检查 `diff --git` 文件头中的绝对路径和越过父目录的路径，标记不支持的补丁记录。

## 快速开始

在仓库根目录使用 **Python 3.11 或更高版本** 即可运行，只需标准库。

```bash
python patchcountscout.py examples/clean.json
python -m pip install .
patchcountscout examples/clean.json --json
```

下一条命令预期返回退出码 1。查看报告即可定位触发复核的原因。

```bash
patchcountscout examples/flagged.json
```

<img src="assets/demo.zh-CN.svg" alt="PatchCountScout 终端实录，clean.json 退出码 0，flagged.json 退出码 1" width="100%">

## 集成示例

### 只改一处，验证判定边界

在内存中修改通过检查的样例，观察判定如何改变。原文件保持不变。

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

预期摘要

```json
{
  "files": 1,
  "hunks": 1,
  "violations": 3
}
```

### 持续集成检查

安装后可在流水线中运行通过样例并保存 JSON 报告。将输入路径换成自己的文件即可执行相同检查。

```bash
patchcountscout examples/clean.json --json > report.json
```

## 输入与输出

`patch` 是相对于输入 JSON 所在目录的文件路径。建议从 `git diff --no-renames` 导出统一格式文本补丁，使用无需引号的 `a/path` 和 `b/path` 文件名及标准分块头。

下表列出 [clean.json](examples/clean.json) 和 [flagged.json](examples/flagged.json) 的字段。括号内为集合大小，横线表示该样例未提供此字段。

| 输入字段 | clean | flagged |
| --- | --- | --- |
| `patch` | `valid.patch` | `invalid.patch` |

报告包含版本 `schema_version`、布尔判定 `ok`、摘要 `summary` 和明细 `details`。以下为两份样例的实测摘要。

| 摘要字段 | clean | flagged |
| --- | --- | --- |
| `files` | `1` | `1` |
| `hunks` | `1` | `1` |
| `violations` | `0` | `3` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## 命令行参考

```text
patchcountscout [-h] [--version] [--json] input
```

使用 `--json` 输出结构化报告，`--version` 查看版本，`-h` 显示帮助。

| 退出码 | 含义 |
| ---: | --- |
| 0 | 输入通过了所配置的检查。 |
| 1 | 输入有效，检查结果需要复核。请查看 `details`。 |
| 2 | 命令或输入有误。请查看标准错误流后再试。 |

## 适用范围与限制

只处理无需引号的 Git 文本补丁子集。带引号的路径、二进制变更和重命名元数据会触发复核。分块行数正确并不代表补丁可以应用，请在目标仓库另行运行 `git apply --check`。

## 开发验证

<img src="assets/badges.zh-CN.svg" alt="Python 3.11+，仅用标准库，版本 0.1.0，0BSD" width="490">

仓库的[工作流](.github/workflows/ci.yml)覆盖 Linux、Windows、macOS 和 Python 3.11、3.12。可在干净的环境中从仓库根目录用 Bash 复核。

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[测试](tests/) · [贡献指南](CONTRIBUTING.md) · [更新记录](CHANGELOG.md)

## 许可证

[Zero-Clause BSD (0BSD)](LICENSE)
