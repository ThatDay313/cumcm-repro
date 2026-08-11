from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Any, Sequence

from . import __version__
from .core import STATE_DIR, create_report, doctor, run_command, scan_project, write_json


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="cumcm-repro",
        description="Audit the reproducibility of a mathematical modeling project.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("--json", action="store_true", help="emit a stable JSON envelope")
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("doctor", help="check the local reproducibility toolchain")

    scan = subparsers.add_parser("scan", help="hash project files into a manifest")
    scan.add_argument("path", nargs="?", default=".", help="project directory (default: current directory)")
    scan.add_argument("--output", help=f"manifest path (default: {STATE_DIR}/manifest.json)")

    run = subparsers.add_parser("run", help="run a model command and record the result")
    run.add_argument("--path", default=".", help="project directory (default: current directory)")
    run.add_argument("--timeout", type=float, help="timeout in seconds")
    run.add_argument("remainder", nargs=argparse.REMAINDER, help="command after --")

    report = subparsers.add_parser("report", help="create Markdown and JSON audit reports")
    report.add_argument("path", nargs="?", default=".", help="project directory (default: current directory)")
    return parser


def execute(args: argparse.Namespace) -> dict[str, Any]:
    if args.command == "doctor":
        return doctor()
    if args.command == "scan":
        root = Path(args.path).resolve()
        manifest = scan_project(root)
        output = Path(args.output).resolve() if args.output else root / STATE_DIR / "manifest.json"
        write_json(output, manifest)
        manifest["output"] = str(output)
        return manifest
    if args.command == "run":
        command: Sequence[str] = args.remainder
        if command and command[0] == "--":
            command = command[1:]
        return run_command(Path(args.path), command, timeout=args.timeout)
    if args.command == "report":
        return create_report(Path(args.path))
    raise ValueError(f"unknown command: {args.command}")


def envelope(ok: bool, command: str | None, *, data: Any = None, error: Exception | None = None) -> dict[str, Any]:
    result: dict[str, Any] = {"ok": ok, "command": command}
    if ok:
        result["data"] = data
    else:
        assert error is not None
        result["error"] = {"type": type(error).__name__, "message": str(error)}
    return result


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        data = execute(args)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        if args.json:
            print(json.dumps(envelope(False, args.command, error=exc), ensure_ascii=False))
        else:
            print(f"error: {exc}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(envelope(True, args.command, data=data), ensure_ascii=False))
    else:
        print_human(args.command, data)
    return 0


def print_human(command: str, data: dict[str, Any]) -> None:
    if command == "doctor":
        for name, detail in data["tools"].items():
            status = "ok" if detail["available"] else "missing"
            print(f"{name}: {status}")
        return
    if command == "scan":
        print(f"hashed {data['file_count']} files ({data['total_bytes']} bytes)")
        print(f"manifest: {data['output']}")
        return
    if command == "run":
        print(f"exit code: {data['exit_code']}")
        print(f"duration: {data['duration_seconds']} seconds")
        print(f"record: {data['record_path']}")
        return
    if command == "report":
        print(f"JSON report: {data['outputs']['json']}")
        print(f"Markdown report: {data['outputs']['markdown']}")


if __name__ == "__main__":
    raise SystemExit(main())
