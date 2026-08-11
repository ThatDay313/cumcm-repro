import json
import sys
import tempfile
import unittest
from pathlib import Path

from cumcm_repro.core import create_report, run_command, scan_project


class CoreTests(unittest.TestCase):
    def test_scan_is_sorted_and_excludes_state(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "b.txt").write_text("b", encoding="utf-8")
            (root / "a.txt").write_text("a", encoding="utf-8")
            (root / ".cumcm-repro").mkdir()
            (root / ".cumcm-repro" / "old.json").write_text("{}", encoding="utf-8")
            (root / "package.egg-info").mkdir()
            (root / "package.egg-info" / "PKG-INFO").write_text("metadata", encoding="utf-8")

            result = scan_project(root)

            self.assertEqual([item["path"] for item in result["files"]], ["a.txt", "b.txt"])
            self.assertEqual(result["file_count"], 2)
            self.assertEqual(result["total_bytes"], 2)
            self.assertTrue(all(len(item["sha256"]) == 64 for item in result["files"]))

    def test_run_records_success(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            result = run_command(root, [sys.executable, "-c", "print('ok')"])

            self.assertEqual(result["exit_code"], 0)
            self.assertEqual(result["stdout"], "ok\n")
            self.assertTrue(Path(result["record_path"]).is_file())

    def test_report_contains_latest_run(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "model.py").write_text("print(1)\n", encoding="utf-8")
            run_command(root, [sys.executable, "model.py"])

            report = create_report(root)

            self.assertEqual(report["latest_run"]["exit_code"], 0)
            markdown = Path(report["outputs"]["markdown"]).read_text(encoding="utf-8")
            self.assertIn("Reproducibility Audit", markdown)
            parsed = json.loads(Path(report["outputs"]["json"]).read_text(encoding="utf-8"))
            self.assertEqual(parsed["manifest"]["file_count"], 1)
            self.assertEqual(parsed["outputs"], report["outputs"])


if __name__ == "__main__":
    unittest.main()
