from __future__ import annotations
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCANNER = ROOT / ".github" / "actions" / "repository-recon" / "scanner.py"
VALIDATOR = ROOT / ".github" / "actions" / "validate-handoff" / "validate.py"
sys.path.insert(0, str(SCANNER.parent))
from scanner import scan_repository


class PublicActionTests(unittest.TestCase):
    def test_recon_inventories_without_reading_secret_or_binary_content(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "README.md").write_text("# Sample project\n", encoding="utf-8")
            (root / "AGENTS.md").write_text("Inspect relevant tests first.\n", encoding="utf-8")
            (root / ".github" / "workflows").mkdir(parents=True)
            (root / ".github" / "workflows" / "ci.yml").write_text("name: CI\n", encoding="utf-8")
            (root / "tests").mkdir()
            (root / "tests" / "test_x.py").write_text("pass\n", encoding="utf-8")
            (root / ".env").write_text("API_TOKEN=do-not-leak", encoding="utf-8")
            (root / "binary.txt").write_bytes(b"\x00\xff")
            report = scan_repository(root)
            self.assertEqual(len(report["scan_id"]), 64)
            self.assertIn(".github/workflows/ci.yml", report["workflow_files"])
            self.assertIn("tests/test_x.py", report["test_paths"])
            self.assertIn("AGENTS.md", report["agent_instruction_files"])
            self.assertNotIn("do-not-leak", json.dumps(report))
            self.assertNotIn("binary.txt", report["safe_project_context"])

    def run_validator(self, **overrides):
        env = os.environ.copy()
        env.update({
            "INPUT_REPOSITORY": "OpenFooty-Data-Engine/football-prediction-app",
            "INPUT_PULL_REQUEST": "42",
            "INPUT_HEAD_SHA": "a" * 40,
            "INPUT_CURRENT_HEAD_SHA": "a" * 40,
            "INPUT_CHANGED_FILES": json.dumps(["app.py", "tests/test_app.py"]),
        })
        env.update(overrides)
        return subprocess.run([sys.executable, str(VALIDATOR)], env=env, capture_output=True, text=True)

    def test_handoff_accepts_exact_valid_snapshot(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "output.txt"
            env = {
                "INPUT_REPOSITORY": "OpenFooty-Data-Engine/football-prediction-app",
                "INPUT_PULL_REQUEST": "42",
                "INPUT_HEAD_SHA": "a" * 40,
                "INPUT_CURRENT_HEAD_SHA": "a" * 40,
                "INPUT_CHANGED_FILES": json.dumps(["app.py", "tests/test_app.py"]),
                "GITHUB_OUTPUT": str(output),
            }
            result = subprocess.run([sys.executable, str(VALIDATOR)], env={**os.environ, **env}, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("validated=true", output.read_text(encoding="utf-8"))

    def test_handoff_rejects_stale_sha_and_unapproved_repo(self):
        stale = self.run_validator(INPUT_CURRENT_HEAD_SHA="b" * 40)
        self.assertNotEqual(stale.returncode, 0)
        scope = self.run_validator(INPUT_REPOSITORY="someone/other-repo")
        self.assertNotEqual(scope.returncode, 0)


if __name__ == "__main__":
    unittest.main()
