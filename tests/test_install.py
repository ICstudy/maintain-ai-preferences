"""Offline CLI tests. All destination directories are disposable."""
from contextlib import redirect_stderr, redirect_stdout
import importlib.util
import io
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
import zipfile


ROOT = Path(__file__).resolve().parents[1]
NAME = "maintain-ai-preferences"
SOURCE = ROOT / "skills" / NAME
EXPECTED = {"SKILL.md", "LICENSE", "agents/openai.yaml",
            "references/review.md", "references/records.md"}
SPEC = importlib.util.spec_from_file_location("installer", ROOT / "install.py")
installer = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(installer)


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

    def seed_previous(self, target, crlf=False):
        # An offline fixture, independent of Git and any previous download. Only
        # the old fingerprint is substituted, in this test process only.
        shutil.copytree(SOURCE, target)
        for name in ("SKILL.md", "references/review.md"):
            (target / name).write_bytes(b"synthetic v0.1.1\n" + name.encode("ascii") + b"\n")
        previous = contents(target)
        patch = mock.patch.object(installer, "OLD_SHA256", installer.fingerprint(previous))
        patch.start()
        self.addCleanup(patch.stop)
        if crlf:
            for name, data in previous.items():
                (target / name).write_bytes(data.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
        return contents(target)

    def simulated(self, *args, success=True):
        # Run the same parser and installation path with the fixture above.
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.dict(os.environ, self.env), mock.patch.object(Path, "cwd", return_value=self.project), \
                mock.patch.object(sys, "argv", ["install.py", *map(str, args)]), \
                redirect_stdout(out), redirect_stderr(err):
            status = installer.main()
        self.assertEqual(status, 0 if success else 1, out.getvalue() + err.getvalue())
        if success and "--check" not in args:
            self.assertEqual(out.getvalue().splitlines()[-3:], list(installer.TIPS))
        else:
            self.assertNotIn("总结一下项目", out.getvalue())
        self.assertNotIn(str(self.home), out.getvalue() + err.getvalue())
        return out.getvalue() if success else err.getvalue()

    def backup(self, root, previous):
        archives = list((root / ".agents").glob(NAME + "-v0.1.1-*.zip"))
        self.assertEqual(len(archives), 1)
        with zipfile.ZipFile(archives[0]) as z:
            self.assertCountEqual(z.namelist(), EXPECTED)
            self.assertEqual({name: z.read(name) for name in EXPECTED}, previous)
        return archives[0]

    def test_upgrade_requires_scope_flag_and_existing_install(self):
        for args in [("--upgrade",), ("--verify", self.personal, "--upgrade"),
                     ("--user", "--upgrade"), ("--project", self.project, "--upgrade", "--check")]:
            self.cli(*args, success=False)
        self.assertFalse((self.home / ".agents").exists())
        self.assertFalse((self.project / ".agents").exists())
        self.seed_previous(self.personal)
        before = contents(self.home)
        self.cli("--user", "--up", success=False)
        self.cli("--user", success=False)
        self.cli("--user", "--upgrade", success=False)  # real release pin rejects the fixture
        self.assertEqual(contents(self.home), before)

    def test_upgrade_user_and_repeat(self):
        previous = self.seed_previous(self.personal)
        before = contents(self.home)
        self.assertIn("未写入", self.simulated("--user", "--upgrade", "--check"))
        self.assertEqual(contents(self.home), before)
        result = self.simulated("--user", "--upgrade")
        self.assertIn("用户级", result)
        archive = self.backup(self.home, previous)
        self.assertIn(archive.name, result)
        self.assertEqual(contents(self.personal), contents(SOURCE))
        self.assertCountEqual((self.home / ".agents").iterdir(), [archive, self.personal.parent])
        self.assertEqual(list(self.personal.parent.iterdir()), [self.personal])
        before = contents(self.home)
        self.cli("--verify", self.personal)
        self.cli("--user", "--upgrade", "--check", preview=True)
        self.assertIn("未重复", self.cli("--user", "--upgrade"))
        self.assertEqual(contents(self.home), before)

    def test_upgrade_project_crlf(self):
        previous = self.seed_previous(self.local, crlf=True)
        self.assertIn("仅装在指定项目", self.simulated("--project", self.project, "--upgrade"))
        self.backup(self.project, previous)
        self.assertFalse(self.personal.exists())
        self.assertEqual(contents(self.local), contents(SOURCE))
        self.cli("--verify", self.local)

    def test_upgrade_same_release_preserves_different_line_endings(self):
        shutil.copytree(SOURCE, self.personal)
        for name, data in contents(self.personal).items():
            lf = data.replace(b"\r\n", b"\n")
            (self.personal / name).write_bytes(lf if data != lf else lf.replace(b"\n", b"\r\n"))
        before = contents(self.home)
        self.cli("--user", "--upgrade", "--check", preview=True)
        self.assertIn("未重复", self.cli("--user", "--upgrade"))
        self.assertEqual(contents(self.home), before)
        self.assertFalse(list(self.home.rglob("*.zip")))

    def test_upgrade_blocks_changed_package(self):
        self.seed_previous(self.personal)
        self.entry = self.project / "install.py"
        shutil.copyfile(ROOT / "install.py", self.entry)
        source = self.project / "skills" / NAME
        shutil.copytree(SOURCE, source)
        for name, data in contents(source).items():
            (source / name).write_bytes(data.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
        with mock.patch.object(installer, "SOURCE", source):
            self.simulated("--user", "--upgrade", "--check")
        (source / "references/records.md").write_bytes(b"changed")
        before = contents(self.home)
        self.assertIn("升级包", self.cli("--user", "--upgrade", success=False))
        self.assertEqual(contents(self.home), before)

    def test_upgrade_refuses_mixed_versions_and_local_edits(self):
        previous = self.seed_previous(self.personal)
        for name in EXPECTED:
            path = self.personal / name
            path.write_bytes(previous[name] + b"private customization")
            before = contents(self.home)
            self.simulated("--user", "--upgrade", success=False)
            self.assertEqual(contents(self.home), before)
            path.write_bytes(previous[name])
        for data in [(SOURCE / "SKILL.md").read_bytes(), previous["SKILL.md"].replace(b"\n", b"\r\n", 1)]:
            (self.personal / "SKILL.md").write_bytes(data)
            before = contents(self.home)
            self.simulated("--user", "--upgrade", "--check", success=False)
            self.assertEqual(contents(self.home), before)

    def test_upgrade_refuses_unexpected_entries(self):
        self.seed_previous(self.personal)
        extra = self.personal / "references/empty"
        extra.mkdir()
        self.simulated("--user", "--upgrade", success=False)
        self.assertTrue(extra.is_dir())
        extra.rmdir()
        (self.personal / ".hidden").write_bytes(b"private")
        before = contents(self.home)
        self.simulated("--user", "--upgrade", success=False)
        self.assertEqual(contents(self.home), before)
        (self.personal / ".hidden").unlink()
        (self.personal / "LICENSE").unlink()
        (self.personal / "LICENSE").mkdir()
        self.simulated("--user", "--upgrade", success=False)
        self.assertTrue((self.personal / "LICENSE").is_dir())
        self.assertFalse(list(self.home.rglob("*.zip")))

    def test_upgrade_refuses_hardlinks(self):
        self.seed_previous(self.personal)
        try:
            os.link(self.personal / "SKILL.md", self.home / "linked")
        except OSError as err:
            self.skipTest("hard links unavailable: " + str(err))
        before = contents(self.home)
        self.simulated("--user", "--upgrade", success=False)
        self.assertEqual(contents(self.home), before)

    def test_upgrade_refuses_symlinks(self):
        self.seed_previous(self.personal)
        for path in [self.personal / "LICENSE", self.personal / "agents",
                     self.personal, self.personal.parent, self.personal.parent.parent]:
            moved = self.home / "elsewhere"
            path.rename(moved)
            try:
                path.symlink_to(moved, target_is_directory=moved.is_dir())
            except OSError as err:
                self.skipTest("symlinks unavailable: " + str(err))
            before = contents(self.home)
            self.simulated("--user", "--upgrade", success=False)
            self.assertEqual(contents(self.home), before)
            self.assertTrue(path.is_symlink())
            path.unlink()
            moved.rename(path)

    def test_upgrade_checks_other_scopes(self):
        self.seed_previous(self.local)
        self.seed_old(self.codex / "skills" / NAME)
        before = contents(self.home)
        for extra in ([], ["--check"]):
            err = self.simulated("--project", self.project, "--upgrade", *extra, success=False)
            self.assertIn("同名", err)
            self.assertIn("Codex", err)
            self.assertEqual(contents(self.home), before)

    def test_upgrade_verifies_backup_before_moving(self):
        previous = self.seed_previous(self.personal)
        with mock.patch.object(zipfile.ZipFile, "read", return_value=b"bad backup"):
            self.assertIn("备份", self.simulated("--user", "--upgrade", success=False))
        with mock.patch.object(os, "fsync", side_effect=OSError("simulated disk full")):
            self.assertIn("备份", self.simulated("--user", "--upgrade", success=False))
        self.assertEqual(contents(self.personal), previous)
        self.assertFalse(list(self.home.rglob("*.old")))
        self.assertFalse(list(self.home.rglob("*.zip")))

    def test_upgrade_rolls_back_failed_readback(self):
        previous = self.seed_previous(self.personal)
        verify = installer.verify

        def fail_new(target, expected):
            if expected != previous:
                raise OSError("simulated failed readback")
            verify(target, expected)

        with mock.patch.object(installer, "verify", fail_new):
            self.assertIn("已恢复", self.simulated("--user", "--upgrade", success=False))
        self.assertEqual(contents(self.personal), previous)
        self.backup(self.home, previous)
        self.assertFalse(list(self.home.rglob("*.old")))

    def test_upgrade_preserves_unexpected_copy_on_rollback(self):
        previous = self.seed_previous(self.personal)

        def occupied(target, expected, locations):
            self.seed_old(target)
            raise OSError("simulated competing installation")

        with mock.patch.object(installer, "write_new", occupied):
            err = self.simulated("--user", "--upgrade", success=False)
        archive = self.backup(self.home, previous)
        self.assertIn("无法确认已恢复", err)
        self.assertIn(archive.name, err)
        self.assertEqual(contents(archive.with_suffix(".old")), previous)
        self.assertEqual((self.personal / "private.txt").read_bytes(), b"keep this file intact")


if __name__ == "__main__":
    unittest.main(verbosity=2)
