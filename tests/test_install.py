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

    def cli(self, *args, success=True, cwd=None, preview=False):
        res = subprocess.run([sys.executable, "-IB", str(self.entry), *map(str, args)],
                             cwd=cwd or self.home, env=self.env, capture_output=True,
                             encoding="utf-8", timeout=15)
        if preview:
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertIn("未写入", res.stdout)
            self.assertNotIn("总结一下项目", res.stdout)
        elif success:
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertIn("项目结束时", res.stdout)
            self.assertIn("以前的项目", res.stdout)
            self.assertGreaterEqual(res.stdout.count("总结一下项目"), 2)
            self.assertIn("旧聊天", res.stdout)
            self.assertIn("各发一次", res.stdout)
            self.assertIn("小结默认留在", res.stdout)
            self.assertIn("原对话", res.stdout)
            self.assertIn("点选", res.stdout)
            self.assertIn("maintain-ai-preferences", res.stdout)
            self.assertNotIn(str(self.home), res.stdout)
        else:
            self.assertNotEqual(res.returncode, 0)
            self.assertNotIn("安装完成", res.stdout)
            self.assertNotIn("总结一下项目", res.stdout)
            self.assertNotIn(str(self.home), res.stderr)
        return res.stdout if success else res.stderr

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

    def seed_old(self, path):
        path.mkdir(parents=True)
        (path / "SKILL.md").write_text(
            "---\nname: " + NAME + "\ndescription: Test only\nmetadata:\n"
            "  version: '0.1.0'\n---\n\nSynthetic earlier version.\n", encoding="utf-8")
        (path / "private.txt").write_bytes(b"keep this file intact")

    def blocked_project(self):
        before = contents(self.home)
        for args in [("--project", self.project), ("--project", self.project, "--check")]:
            err = self.cli(*args, success=False)
            self.assertIn("同名", err)
            self.assertIn("用户级", err)
            self.assertEqual(contents(self.home), before)
            self.assertFalse((self.project / ".agents").exists())

    def test_user_copy_blocks_project(self):
        self.seed_old(self.personal)
        self.blocked_project()

    def test_default_codex_conflict(self):
        del self.env["CODEX_HOME"]
        self.seed_old(self.codex / "skills" / NAME)
        self.blocked_project()

    def test_custom_codex_conflict(self):
        custom = self.home / "自选 目录"
        self.env["CODEX_HOME"] = str(custom)
        self.seed_old(custom / "skills" / NAME)
        self.blocked_project()

    def test_same_version_other_scope(self):
        self.cli("--user")
        self.blocked_project()

    def test_two_active_user_locations(self):
        self.seed_old(self.personal)
        self.seed_old(self.codex / "skills" / NAME)
        self.blocked_project()
        self.assertIn("同名", self.cli("--user", success=False))

    def test_conflict_after_manual_copy(self):
        shutil.copytree(SOURCE, self.local)
        self.seed_old(self.personal)
        before = contents(self.home)
        for args in [("--project", self.project), ("--verify", self.local)]:
            self.assertIn("同名", self.cli(*args, success=False))
        self.assertEqual(contents(self.home), before)

    def test_git_parent_conflict(self):
        root = self.project
        (root / ".git").mkdir()
        self.seed_old(self.local)
        self.project = root / "一级目录" / "二级目录"
        self.project.mkdir(parents=True)
        before = contents(self.home)
        self.assertIn("同名", self.cli("--project", self.project, success=False))
        self.assertIn("同名", self.cli("--user", success=False, cwd=self.project))
        self.assertFalse((self.project / ".agents").exists())
        self.assertFalse(self.personal.exists())
        self.assertEqual(contents(self.home), before)

    def test_nested_repo_boundary(self):
        (self.project / ".git").mkdir()
        self.seed_old(self.local)
        other = self.project / "独立仓库"
        other.mkdir()
        (other / ".git").write_text("gitdir: external\n", encoding="utf-8")
        before = contents(self.local)
        self.cli("--project", other)
        self.assertEqual(before, contents(self.local))
        self.assertTrue((other / ".agents" / "skills" / NAME).is_dir())

    def test_check_and_home_guard(self):
        self.cli("--project", self.project, "--check", preview=True)
        self.cli("--user", "--check", preview=True)
        self.cli("--project", self.home, success=False)
        self.assertFalse((self.project / ".agents").exists())
        self.assertFalse((self.home / ".agents").exists())
        self.assertEqual(contents(self.home), {})

    def test_project_repeat_and_verify(self):
        for args in [("--project", self.project), ("--project", self.project),
                     ("--verify", self.local)]:
            self.assertIn("仅装在指定项目", self.cli(*args))
        self.assertEqual(contents(self.local), contents(SOURCE))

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
