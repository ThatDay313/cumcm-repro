---
name: cumcm-repro
description: Audit mathematical modeling and CUMCM project reproducibility with the cumcm-repro CLI. Use when checking project file integrity, local tool availability, exact model-command execution, or generating Markdown and JSON reproducibility evidence.
---

# CUMCM Repro

Use the installed `cumcm-repro` command to collect deterministic evidence. Keep interpretation separate from collection.

## Workflow

1. Verify the command exists:

   ```powershell
   Get-Command cumcm-repro
   ```

2. Inspect the environment without writing project files:

   ```powershell
   cumcm-repro --json doctor
   ```

3. Confirm the intended project root, then create a file manifest:

   ```powershell
   cumcm-repro --json scan C:\path\to\project
   ```

4. Run a model command only when the user supplied or approved that exact command:

   ```powershell
   cumcm-repro --json run --path C:\path\to\project -- python model.py
   ```

5. Generate final evidence:

   ```powershell
   cumcm-repro --json report C:\path\to\project
   ```

Read `.cumcm-repro/report.md` for the human summary and `.cumcm-repro/report.json` for exact structured data.

## Guardrails

- Treat `run -- ...` as arbitrary local command execution. Review the command and target directory first.
- Do not claim numerical correctness from a successful exit code; the CLI records reproducibility evidence, not model validity.
- Do not edit the generated manifest to hide missing or changed files.
- Do not commit `.cumcm-repro/` records if they contain sensitive model output or local paths without checking them first.
