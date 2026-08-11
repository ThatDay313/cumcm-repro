from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Sequence


STATE_DIR = ".cumcm-repro"
EXCLUDED_DIRS = {".git", STATE_DIR, ".venv", "venv", "__pycache__", "node_modules"}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def scan_project(root: Path) -> dict[str, Any]:
    root = root.resolve()
    if not root.is_dir():
        raise ValueError(f"project directory does not exist: {root}")

    files: list[dict[str, Any]] = []
    for path in sorted(root.rglob("*")):
        relative = path.relative_to(root)
        if any(part in EXCLUDED_DIRS or part.endswith(".egg-info") for part in relative.parts):
            continue
        if not path.is_file() or path.is_symlink():
            continue
        size = path.stat().st_size
        files.append(
            {
                "path": relative.as_posix(),
                "size": size,
                "sha256": sha256_file(path),
            }
        )

    return {
        "schema_version": 1,
        "generated_at": utc_now(),
        "root": str(root),
        "file_count": len(files),
        "total_bytes": sum(item["size"] for item in files),
        "files": files,
    }


def doctor() -> dict[str, Any]:
    tools = {}
    for name in ("git", "xelatex"):
        path = shutil.which(name)
        tools[name] = {"available": path is not None, "path": path}
    tools["python"] = {
        "available": True,
        "path": sys.executable,
        "version": sys.version.split()[0],
    }
    return {
        "schema_version": 1,
        "generated_at": utc_now(),
        "offline": True,
        "auth_required": False,
        "tools": tools,
    }


def run_command(root: Path, command: Sequence[str], timeout: float | None = None) -> dict[str, Any]:
    root = root.resolve()
    if not root.is_dir():
        raise ValueError(f"project directory does not exist: {root}")
    if not command:
        raise ValueError("no command supplied after --")

    started_at = utc_now()
    start = time.monotonic()
    timed_out = False
    try:
        completed = subprocess.run(
            list(command),
            cwd=root,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            shell=False,
            check=False,
        )
        exit_code = completed.returncode
        stdout = completed.stdout
        stderr = completed.stderr
    except subprocess.TimeoutExpired as exc:
        timed_out = True
        exit_code = None
        stdout = _decode_timeout_stream(exc.stdout)
        stderr = _decode_timeout_stream(exc.stderr)

    result = {
        "schema_version": 1,
        "started_at": started_at,
        "duration_seconds": round(time.monotonic() - start, 6),
        "root": str(root),
        "command": list(command),
        "exit_code": exit_code,
        "timed_out": timed_out,
        "stdout": stdout,
        "stderr": stderr,
    }
    state = root / STATE_DIR / "runs"
    state.mkdir(parents=True, exist_ok=True)
    filename = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ.json")
    output = state / filename
    write_json(output, result)
    result["record_path"] = str(output)
    return result


def _decode_timeout_stream(value: str | bytes | None) -> str:
    if value is None:
        return ""
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    return value


def latest_run(root: Path) -> dict[str, Any] | None:
    run_dir = root / STATE_DIR / "runs"
    candidates = sorted(run_dir.glob("*.json")) if run_dir.is_dir() else []
    if not candidates:
        return None
    return json.loads(candidates[-1].read_text(encoding="utf-8"))


def create_report(root: Path) -> dict[str, Any]:
    root = root.resolve()
    manifest = scan_project(root)
    environment = doctor()
    run = latest_run(root)
    state = root / STATE_DIR
    state.mkdir(parents=True, exist_ok=True)
    manifest_path = state / "manifest.json"
    report_json_path = state / "report.json"
    report_md_path = state / "report.md"
    write_json(manifest_path, manifest)

    report = {
        "schema_version": 1,
        "generated_at": utc_now(),
        "root": str(root),
        "manifest": {
            "path": str(manifest_path),
            "file_count": manifest["file_count"],
            "total_bytes": manifest["total_bytes"],
        },
        "environment": environment,
        "latest_run": run,
        "outputs": {
            "json": str(report_json_path),
            "markdown": str(report_md_path),
        },
    }
    write_json(report_json_path, report)
    report_md_path.write_text(_render_markdown(report), encoding="utf-8")
    return report


def _render_markdown(report: dict[str, Any]) -> str:
    tools = report["environment"]["tools"]
    tool_rows = "\n".join(
        f"| {name} | {'yes' if detail['available'] else 'no'} | {detail.get('version') or detail.get('path') or '-'} |"
        for name, detail in tools.items()
    )
    run = report["latest_run"]
    if run is None:
        run_section = "No command run has been recorded."
    else:
        command = " ".join(run["command"])
        run_section = (
            f"- Command: `{command}`\n"
            f"- Exit code: `{run['exit_code']}`\n"
            f"- Timed out: `{str(run['timed_out']).lower()}`\n"
            f"- Duration: `{run['duration_seconds']}` seconds"
        )
    return (
        "# Reproducibility Audit\n\n"
        f"Generated: `{report['generated_at']}`\n\n"
        "## Project snapshot\n\n"
        f"- Files: `{report['manifest']['file_count']}`\n"
        f"- Total bytes: `{report['manifest']['total_bytes']}`\n\n"
        "## Environment\n\n"
        "| Tool | Available | Version or path |\n"
        "| --- | --- | --- |\n"
        f"{tool_rows}\n\n"
        "## Latest recorded run\n\n"
        f"{run_section}\n"
    )


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
