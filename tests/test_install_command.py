"""Tests for the cross-host `rishi-ai-mcp install` command.

Codex and OpenCode both need two things a bare pip install does not place:
the bundled rishi-reading skill copied into the host's skill directory, and
a local stdio MCP entry. The installer owns those two steps; tests inject a
runner and temporary home so no real host configuration is touched.
"""

import contextlib
import io
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from rishi_ai_mcp import __version__, install_hosts

ROOT = Path(__file__).resolve().parents[1]


class TestInstallHosts(unittest.TestCase):
    def test_codex_copies_skill_and_configures_pinned_mcp(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            calls = []
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                rc = install_hosts(["codex"], home=home,
                                   runner=lambda cmd: calls.append(list(cmd)))
            self.assertEqual(rc, 0, out.getvalue())
            skill = home / ".codex" / "skills" / "rishi-reading"
            self.assertTrue((skill / "SKILL.md").is_file())
            self.assertTrue((skill / "contract.md").is_file())
            self.assertTrue((skill / "references" / "chart-walk-order.md").is_file())
            self.assertEqual(calls, [[
                "codex", "mcp", "add", "vedic-astrology",
                "--", "uvx", f"rishi-ai-mcp=={__version__}",
            ]])

    def test_opencode_copies_skill_and_configures_global_mcp(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            calls = []
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                rc = install_hosts(["opencode"], home=home,
                                   runner=lambda cmd: calls.append(list(cmd)))
            self.assertEqual(rc, 0, out.getvalue())
            skill = home / ".config" / "opencode" / "skills" / "rishi-reading"
            self.assertTrue((skill / "SKILL.md").is_file())
            self.assertTrue((skill / "contract.md").is_file())
            self.assertTrue((skill / "references" / "sensitive-questions.md").is_file())
            self.assertEqual(calls, [[
                "opencode", "mcp", "add", "--global", "vedic-astrology",
                "--", "uvx", f"rishi-ai-mcp=={__version__}",
            ]])

    def test_all_installs_both_hosts_without_duplicate_commands(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            calls = []
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                rc = install_hosts(["all"], home=home,
                                   runner=lambda cmd: calls.append(list(cmd)))
            self.assertEqual(rc, 0, out.getvalue())
            self.assertEqual(len(calls), 2)
            self.assertEqual({c[0] for c in calls}, {"codex", "opencode"})

    def test_dry_run_writes_nothing_and_runs_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            calls = []
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                rc = install_hosts(["codex", "opencode"], home=home, dry_run=True,
                                   runner=lambda cmd: calls.append(list(cmd)))
            self.assertEqual(rc, 0)
            self.assertEqual(calls, [])
            self.assertFalse((home / ".codex").exists())
            self.assertFalse((home / ".config").exists())
            self.assertIn("uvx", out.getvalue())

    def test_missing_host_cli_fails_clearly(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)

            def missing(_cmd):
                raise FileNotFoundError("codex")

            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                rc = install_hosts(["codex"], home=home, runner=missing)
            self.assertEqual(rc, 1)
            self.assertIn("codex", out.getvalue().lower())
            self.assertIn("not found", out.getvalue().lower())


class TestInstallCli(unittest.TestCase):
    def test_cli_dispatches_install_and_does_not_start_mcp(self):
        proc = subprocess.run(
            [sys.executable, str(ROOT / "rishi_ai_mcp.py"),
             "install", "--host", "codex", "--dry-run"],
            capture_output=True, text=True, timeout=60, check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("codex mcp add vedic-astrology", proc.stdout)
        self.assertIn("would install", proc.stdout.lower())


if __name__ == "__main__":
    unittest.main()
