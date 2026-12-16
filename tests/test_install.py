"""Offline CLI tests. All destination directories are disposable."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
NAME = "maintain-ai-preferences"
SOURCE = ROOT / "skills" / NAME
EXPECTED = {"SKILL.md", "LICENSE", "agents/openai.yaml",
            "references/review.md", "references/records.md"}


def contents(folder):
    return {p.relative_to(folder).as_posix(): p.read_bytes()
            for p in folder.rglob("*") if p.is_file()}


class Install(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.home = Path(work.name) / "模拟用户 甲"
        self.home.mkdir()
        self.project = self.home / "旧项目 1"
        self.project.mkdir()
        self.personal = self.home / ".agents" / "skills" / NAME
        self.local = self.project / ".agents" / "skills" / NAME
        self.codex = self.home / ".codex"
        self.env = dict(os.environ, HOME=str(self.home), USERPROFILE=str(self.home),
                        CODEX_HOME=str(self.codex))
        self.entry = ROOT / "install.py"

    def cli(self, *args, success=True):
        res = subprocess.run([sys.executable, "-IB", str(self.entry), *map(str, args)],
                             cwd=self.home, env=self.env, capture_output=True,
                             encoding="utf-8", timeout=15)
        if success:
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertIn("项目结束时", res.stdout)
            self.assertIn("以前的项目", res.stdout)
            self.assertGreaterEqual(res.stdout.count("总结一下项目"), 2)
            self.assertIn("旧聊天", res.stdout)
            self.assertIn("maintain-ai-preferences", res.stdout)
            self.assertNotIn(str(self.home), res.stdout)
        else:
            self.assertNotEqual(res.returncode, 0)
            self.assertNotIn("安装完成", res.stdout)
            self.assertNotIn("总结一下项目", res.stdout)
        return res.stdout

    def test_user_and_repeat(self):
        self.cli("--user")
        self.assertEqual(set(contents(self.personal)), EXPECTED)
        self.assertEqual(contents(self.personal), {p: (SOURCE/p).read_bytes() for p in EXPECTED})
        self.assertEqual(len(contents(self.home)), len(EXPECTED))
        stamps = {p: p.stat().st_mtime_ns for p in self.personal.rglob("*")}
        self.assertIn("未重复", self.cli("--user"))
        self.assertIn("核对", self.cli("--verify", self.personal))
        self.assertEqual(stamps, {p: p.stat().st_mtime_ns for p in self.personal.rglob("*")})

    def test_project_only(self):
        self.assertIn("仅装在指定项目", self.cli("--project", self.project))
        self.assertEqual(set(contents(self.local)), EXPECTED)
        self.assertFalse(self.personal.exists())
        self.assertFalse((self.home / "AGENTS.md").exists())
        self.assertFalse(self.codex.exists())

    def test_wrong_copy(self):
        self.cli("--user")
        (self.personal / "references" / "review.md").write_bytes(b"customized")
        before = contents(self.home)
        self.cli("--user", success=False)
        self.cli("--verify", self.personal, success=False)
        self.assertEqual(before, contents(self.home))

    def test_existing_other_scope(self):
        existing = self.codex / "skills" / NAME
        existing.mkdir(parents=True)
        (existing / "SKILL.md").write_bytes(b"keep")
        before = contents(self.home)
        self.cli("--user", success=False)
        self.assertEqual(before, contents(self.home))
        self.assertFalse(self.personal.exists())

    def test_verify_cannot_install(self):
        self.cli("--verify", self.personal, success=False)
        self.cli("--verify", SOURCE, success=False)
        self.cli("--project", self.home / "missing", success=False)
        self.cli(success=False)
        self.assertEqual(contents(self.home), {})

    def test_incomplete_source(self):
        self.entry = self.project / "install.py"
        shutil.copyfile(ROOT / "install.py", self.entry)
        self.cli("--user", success=False)
        self.assertFalse(self.personal.exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
