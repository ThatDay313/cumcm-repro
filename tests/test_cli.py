import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from cumcm_repro.cli import main


class CliTests(unittest.TestCase):
    def test_doctor_json_contract(self):
        output = io.StringIO()
        with redirect_stdout(output):
            exit_code = main(["--json", "doctor"])

        payload = json.loads(output.getvalue())
        self.assertEqual(exit_code, 0)
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["command"], "doctor")
        self.assertFalse(payload["data"]["auth_required"])

    def test_scan_json_contract(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "input.csv").write_text("x\n1\n", encoding="utf-8")
            output = io.StringIO()
            with redirect_stdout(output):
                exit_code = main(["--json", "scan", str(root)])

            payload = json.loads(output.getvalue())
            self.assertEqual(exit_code, 0)
            self.assertEqual(payload["data"]["file_count"], 1)
            self.assertTrue((root / ".cumcm-repro" / "manifest.json").is_file())

    def test_run_without_command_returns_json_error(self):
        output = io.StringIO()
        with redirect_stdout(output):
            exit_code = main(["--json", "run", "--"])

        payload = json.loads(output.getvalue())
        self.assertEqual(exit_code, 1)
        self.assertFalse(payload["ok"])
        self.assertEqual(payload["error"]["type"], "ValueError")


if __name__ == "__main__":
    unittest.main()

