"""Exercise the public installer CLI against disposable projects."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import tomllib
import unittest

ROOT = Path(__file__).resolve().parents[1]
ROLES = ("bob", "daisuki-chan", "hiram")


class InstallerTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.target = Path(temp.name).resolve() / "project with spaces"
        self.target.mkdir()

    def install(self, *args, expected=0):
        result = subprocess.run(
            [sys.executable, ROOT / "src/install_team.py", self.target, *args],
            cwd=self.target.parent, text=True, capture_output=True,
        )
        self.assertEqual(result.returncode, expected, result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        return result.stderr

    def test_role_parity_and_repeat_install(self):
        self.install()
        for name in ROLES:
            relative = Path(".codex/agents") / f"{name}.toml"
            raw = (self.target / relative).read_bytes()
            self.assertEqual(raw, (ROOT / relative).read_bytes())
            role = tomllib.loads(raw.decode())
            self.assertEqual(role["name"], name)
            md = (self.target / ".claude/agents" / f"{name}.md").read_text(encoding="utf-8")
            start, header, body = md.split("---\n", 2)
            self.assertEqual(start, "")
            fields = dict(line.split(": ", 1) for line in header.splitlines())
            self.assertEqual(fields["name"], name)
            self.assertEqual(json.loads(fields["description"]), role["description"])
            self.assertEqual(body.strip(), role["developer_instructions"].strip())
        self.install("--check")
        self.install()

    def test_check_does_not_install(self):
        self.assertIn("missing", self.install("--check", expected=1))
        self.assertEqual(list(self.target.iterdir()), [])

    def test_conflict_stops_entire_install(self):
        existing = self.target / ".claude/agents/hiram.md"
        existing.parent.mkdir(parents=True)
        existing.write_bytes(b"custom")
        self.assertIn("conflict", self.install(expected=1))
        self.assertEqual(existing.read_bytes(), b"custom")
        self.assertFalse((self.target / ".codex").exists())
        self.assertEqual(list(existing.parent.iterdir()), [existing])

    def test_codex_only_and_drift(self):
        self.install("--codex-only")
        self.install("--codex-only", "--check")
        self.assertFalse((self.target / ".claude").exists())
        path = self.target / ".codex/agents/bob.toml"
        path.write_bytes(b"custom")
        self.assertIn("conflict", self.install("--check", expected=1))
        self.assertEqual(path.read_bytes(), b"custom")

    def test_linked_directory_and_dangling_file(self):
        outside = self.target.parent / "outside"
        outside.mkdir()
        link = self.target / ".codex"
        try:
            link.symlink_to(outside, target_is_directory=True)
        except OSError as exc:
            self.skipTest(f"cannot create symlinks here: {exc}")
        self.assertIn("symlink", self.install(expected=1))
        link.unlink()
        agents = link / "agents"
        agents.mkdir(parents=True)
        (agents / "bob.toml").symlink_to(outside / "absent")
        self.assertIn("symlink", self.install(expected=1))
        self.assertEqual(list(outside.iterdir()), [])
