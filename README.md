# cumcm-repro

`cumcm-repro` is a small, offline-first CLI for auditing whether a mathematical
modeling project can be reproduced. It records the exact project files,
environment tools, and model command result in machine-readable JSON and a
reviewable Markdown report.

It is designed for CUMCM and similar modeling projects, but it does not contain
competition problems, datasets, papers, or model answers.

中文简介：这是一个用于数学建模项目可复现性检查的命令行工具。它不会代写
论文，而是帮助参赛者和评审者核对输入文件、运行记录与环境信息。

## Why this exists

Modeling projects often depend on an undocumented local environment, modified
input files, or a command that only the author knows how to run. A repository
may contain code without enough evidence to reproduce its reported results.

`cumcm-repro` creates four concrete pieces of evidence:

1. a SHA-256 manifest of project files;
2. a local toolchain check;
3. a timestamped record of an exact model command;
4. Markdown and JSON audit reports.

## Installation

Python 3.10 or newer is required.

```powershell
git clone https://github.com/ThatDay313/cumcm-repro.git
cd cumcm-repro
python -m pip install -e .
```

The initial release has no runtime dependencies outside the Python standard
library.

## Quick start

Run these commands inside a modeling project:

```powershell
cumcm-repro doctor
cumcm-repro scan .
cumcm-repro run -- python model.py
cumcm-repro report .
```

Generated evidence is stored under `.cumcm-repro/`. Add that directory to the
project's `.gitignore` if the records should remain local.

## Commands

### `doctor`

Checks Python, Git, and XeLaTeX availability. It runs offline and requires no
authentication.

```powershell
cumcm-repro --json doctor
```

### `scan`

Hashes regular project files. Git internals, virtual environments,
`node_modules`, Python caches, and prior `.cumcm-repro` output are excluded.
Symbolic links are not followed.

```powershell
cumcm-repro scan C:\path\to\model-project
cumcm-repro --json scan . --output manifest.json
```

### `run`

Runs an exact command without a shell and records stdout, stderr, exit code,
duration, and timeout status.

```powershell
cumcm-repro run -- python model.py
cumcm-repro --json run --path . --timeout 300 -- python model.py
```

### `report`

Creates `.cumcm-repro/report.md` and `.cumcm-repro/report.json` from a fresh
file scan, the current environment, and the latest recorded run.

```powershell
cumcm-repro report .
```

## JSON contract

With global `--json`, successful commands return:

```json
{"ok": true, "command": "doctor", "data": {}}
```

Handled errors return a non-zero exit status and this shape:

```json
{"ok": false, "command": "run", "error": {"type": "ValueError", "message": "no command supplied after --"}}
```

Command data is versioned with `schema_version`. Secrets are never required or
printed by the CLI. Output from the user's model command is recorded verbatim,
so users should avoid commands that print secrets.

## Development

```powershell
python -m pip install -e .
python -m unittest discover -s tests -v
cumcm-repro --json doctor
```

Run the unit tests locally with Python 3.10 or newer before publishing changes.

## Scope

Version 0.1.0 intentionally does not execute notebooks, compare numerical
tolerances, compile papers, upload reports, or call an AI service. Those
capabilities should only be added after concrete user reports show which ones
are needed.

## License

MIT
