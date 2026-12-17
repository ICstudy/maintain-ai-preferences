"""Optional offline installer. Only copies the named skill after an explicit choice."""
import argparse
import hashlib
import os
from pathlib import Path
import stat
import sys
import uuid
import zipfile

NAME = "maintain-ai-preferences"
SOURCE = Path(__file__).resolve().parent / "skills" / NAME
FILES = ("LICENSE", "agents/openai.yaml", "references/records.md",
         "references/review.md", "SKILL.md")
# Only --upgrade uses release fingerprints. See fingerprint() for the format.
# v0.1.1 from ICstudy/maintain-ai-preferences, commit 77797f137abd.
OLD_SHA256 = "1aafbe0f3221ba648a05f8d68f38cd4d424b10d8df89a7ce4815f112e7101b8d"
PACKAGE_SHA256 = "b96144b435ff98dbd3c6571f56d2c7e22ba790460eb838ad85c840b5bc6b3bfe"

# The same three-line receipt is shown in the two installation guides.
TIPS = (
    "新项目结束时，在原对话发「总结一下项目」。没触发时，点选 maintain-ai-preferences 再发。",
    "以前的项目也能用。只要旧聊天能继续、关键记录还在、该项目能用这个技能，就逐个回到原对话，各发一次「总结一下项目」。",
    "小结默认留在对话里，不会自动写入记忆库。可以把有用的几行带到下次对话。",
)


class InstallError(Exception):
    pass


def is_link(path):
    try:
        info = path.lstat()
    except FileNotFoundError:
        return False
    return stat.S_ISLNK(info.st_mode) or bool(
        getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)


def payload(root, strict=False):
    entries = set()
    for folder in (root, root / "agents", root / "references"):
        if is_link(folder) or not folder.is_dir():
            raise InstallError("找不到完整技能目录，或目录是链接。请检查所选位置。")
        if strict:
            entries.update(p.relative_to(root).as_posix() for p in folder.iterdir())
    if strict and entries != set(FILES) | {"agents", "references"}:
        raise InstallError("技能目录有额外、改名或缺失的条目。请保留原件，手动核对。")
    result = {}
    for name in FILES:
        p = root / name
        if (is_link(p) or not p.is_file() or (strict and p.stat().st_nlink != 1)
                or not 0 < p.stat().st_size <= 262144):
            raise InstallError("技能文件缺失或格式异常，请检查 " + name)
        result[name] = p.read_bytes()
    return result


def fingerprint(files):
    """Hash sorted names and SHA-256 digests. Allow whole-file Git CRLF checkouts."""
    digest = hashlib.sha256()
    for name in sorted(FILES):
        data = files[name]
        if b"\n" not in data.replace(b"\r\n", b""):
            data = data.replace(b"\r\n", b"\n")
        digest.update(name.encode("ascii") + b"\0" + hashlib.sha256(data).digest())
    return digest.hexdigest()


def verify(target, expected):
    if payload(target, strict=True) != expected:
        raise InstallError("同名技能与当前版本不一致。请先备份并核对差异，未覆盖原件。")


def present(path):
    # Include broken links. An inaccessible path is not a safe negative.
    try:
        path.lstat()
    except FileNotFoundError:
        return False
    return True


def canonical(path):
    return Path(os.path.abspath(path.expanduser()))


def slot(folder):
    return folder / ".agents" / "skills" / NAME


def project_roots(project):
    """Only known skill paths, from the selected folder to the nearest Git root."""
    yield project
    upper = []
    for directory in (project, *project.parents):
        if directory != project:
            upper.append(directory)
        if present(directory / ".git"):
            yield from upper
            break


def location_id(path):
    # Resolve parent aliases without following a symlink in the named skill itself.
    return path.parent.resolve() / path.name


def check_conflicts(target, locations):
    chosen = location_id(target)
    hits = [label for path, label in locations.items()
            if path != target and present(path) and location_id(path) != chosen]
    if hits:
        raise InstallError(
            "发现同名技能，位置为" + "、".join(dict.fromkeys(hits)) +
            "。已停止，未覆盖旧副本。请先核对现有版本和使用范围，只保留一个生效来源。")


def write_new(target, expected, locations):
    target.parent.mkdir(parents=True, exist_ok=True)
    target.mkdir()  # Exclusive creation. Write SKILL.md last, after its dependencies.
    files, directories = [], [target]
    try:
        for name in FILES:
            path = target / name
            if path.parent not in directories:
                path.parent.mkdir()
                directories.append(path.parent)
            with path.open("xb") as stream:
                files.append((path, os.fstat(stream.fileno()), expected[name]))
                stream.write(expected[name])
        verify(target, expected)
        check_conflicts(target, locations)
    except BaseException:
        # Clean up only what this invocation created, never a pre-existing directory.
        for path, created, data in reversed(files):
            try:
                if (not is_link(target) and not is_link(path.parent)
                        and os.path.samestat(created, path.lstat())
                        and path.stat().st_size <= len(data) and data.startswith(path.read_bytes())):
                    path.unlink()
            except OSError:
                pass
        for path in reversed(directories):
            try:
                if not is_link(target) and not is_link(path):
                    path.rmdir()
            except OSError:
                pass
        raise


def backup_old(path, previous):
    # A ZIP next to skills/, never another discoverable copy inside skills/.
    created = None
    try:
        with path.open("xb") as stream:
            created = os.fstat(stream.fileno())
            with zipfile.ZipFile(stream, "w") as archive:
                for name in FILES:
                    archive.writestr(name, previous[name])
            stream.flush()
            os.fsync(stream.fileno())
        with zipfile.ZipFile(path) as archive:
            if (archive.namelist() != list(FILES)
                    or any(archive.read(name) != previous[name] for name in FILES)):
                raise zipfile.BadZipFile("backup mismatch")
    except (OSError, RuntimeError, zipfile.BadZipFile) as err:
        try:
            if created and os.path.samestat(created, path.lstat()):
                path.unlink()
        except OSError:
            pass
        raise InstallError("备份写入或核对失败，原安装未改动。请检查权限及空间。") from err


def upgrade(target, previous, expected, locations):
    # Never replace individual files in an existing directory. Keep the original
    # intact until both the backup and the new installation have been verified.
    backup = target.parent.parent / (NAME + "-v0.1.1-" + uuid.uuid4().hex[:12] + ".zip")
    saved = backup.with_suffix(".old")
    relative = backup.relative_to(target.parents[2]).as_posix()
    backup_old(backup, previous)
    verify(target, previous)
    check_conflicts(target, locations)
    if present(saved):
        raise InstallError("暂存目录已存在，原安装未改动。")
    target.rename(saved)
    try:
        verify(saved, previous)
        write_new(target, expected, locations)
    except BaseException as err:
        try:
            if present(target):
                raise InstallError("目标目录仍被占用。")
            saved.rename(target)
            verify(target, previous)
        except (InstallError, OSError, RuntimeError) as rollback:
            raise InstallError(
                "升级失败，无法确认已恢复。请保留现场，核对原目录及同名 .old 暂存目录。"
                "先移走异常副本，再将以下备份解压至空的原技能目录。" + relative) from rollback
        raise InstallError("升级失败，原版已恢复并逐份核对。备份位于 " + relative) from err
    try:
        verify(saved, previous)
        for name in FILES:
            (saved / name).unlink()
        (saved / "agents").rmdir()
        (saved / "references").rmdir()
        saved.rmdir()
    except (InstallError, OSError, RuntimeError) as err:
        raise InstallError("新版已核对，旧版暂存目录未清理完。请检查同名 .old 目录。"
                           "备份位于 " + relative) from err
    return "已从 v0.1.1 升级，五份文件均已回读核对。备份位于 " + relative


def run(args):
    if args.upgrade and is_link(SOURCE.parent):
        raise InstallError("升级包技能目录含链接，请使用完整发行包。")
    expected = payload(SOURCE, strict=args.upgrade)
    if args.upgrade and fingerprint(expected) != PACKAGE_SHA256:
        raise InstallError("升级包技能文件与公开版不符。请使用完整发行包。")
    skill = expected["SKILL.md"].decode("utf-8").replace("\r\n", "\n")
    if ("\nname: " + NAME + "\n" not in skill or
            not all(line in skill for line in TIPS)):
        raise InstallError("安装说明与技能不匹配，请使用同一版本的完整包。")
    home = canonical(Path.home())
    personal = slot(home)
    codex_home = canonical(Path(os.environ.get("CODEX_HOME") or home / ".codex"))
    codex_skill = codex_home / "skills" / NAME
    project = canonical(Path.cwd())
    if args.verify is not None:
        target = canonical(args.verify)
        if target.name != NAME or target.resolve() == SOURCE:
            raise InstallError("请提供独立的已安装技能目录，不要选择源码目录。")
        user_slots = {location_id(personal), location_id(codex_skill)}
        project_scope = (location_id(target) not in user_slots and
                         target.parent.name == "skills" and target.parent.parent.name == ".agents")
        if project_scope:
            project = target.parents[2]
    else:
        project_scope = args.project is not None
        if project_scope:
            project = canonical(args.project)
            if project.resolve() == home.resolve():
                raise InstallError("项目目录与用户主目录相同。请指定独立项目，或选用户级安装。")
        root = project if project_scope else home
        if not root.is_dir() or is_link(root):
            raise InstallError("请选择一个已存在的普通目录。")
        target = slot(root)

    if is_link(target.parent.parent) or is_link(target.parent):
        raise InstallError("技能目录含链接，请手动核对目标后安装。")
    locations = {personal: "用户级 .agents 目录", codex_skill: "用户级 Codex 技能目录"}
    for folder in project_roots(project):
        locations.setdefault(slot(folder), "当前项目" if folder == project else "上级仓库目录")
    check_conflicts(target, locations)
    already = present(target)
    if args.upgrade:
        if not already:
            raise InstallError("目标范围没有已安装技能。升级不会新装。")
        previous = payload(target, strict=True)
        installed = fingerprint(previous)
        if installed == PACKAGE_SHA256:
            # Both are the current release. Preserve the installed line endings
            # and use the actual original bytes for the second read.
            expected = previous
        else:
            if installed != OLD_SHA256:
                raise InstallError("仅支持升级未经改动的公开版 v0.1.1。请保留原件，手动核对。")
            if args.check:
                return "可从公开版 v0.1.1 升级。仅检查，未写入。", None
            return upgrade(target, previous, expected, locations), project_scope
    if already or args.verify is not None:
        verify(target, expected)
    if args.check:
        return ("目标已是相同版本。" if already else "已检查常用位置。") + "仅检查，未写入。", None
    if args.verify is not None:
        return "已核对目标目录的全部技能文件，与此版本一致。", project_scope
    if already:
        return "同一版本已存在，已复核文件，未重复安装。", project_scope
    write_new(target, expected, locations)
    return "技能文件安装完成，已逐一回读核对。", project_scope


def main():
    parser = argparse.ArgumentParser(description="离线安装或核对 Maintain AI Preferences。",
                                     allow_abbrev=False)
    scope = parser.add_mutually_exclusive_group(required=True)
    scope.add_argument("--user", action="store_true", help="给当前用户的多个 Codex 项目使用")
    scope.add_argument("--project", type=Path, metavar="DIR", help="仅用于指定项目")
    scope.add_argument("--verify", type=Path, metavar="SKILL_DIR", help="只读核对已安装目录")
    parser.add_argument("--check", action="store_true", help="只检查，不安装或升级")
    parser.add_argument("--upgrade", action="store_true", help="仅升级当前范围的原装公开版 v0.1.1")
    args = parser.parse_args()
    if args.verify is not None and (args.check or args.upgrade):
        parser.error("--check 和 --upgrade 仅与 --user 或 --project 配合使用。")
    try:
        message, limited = run(args)
    except (InstallError, OSError, UnicodeError, RuntimeError) as err:
        reason = str(err) if isinstance(err, InstallError) else "无法完成文件核对，请检查权限和目录。"
        print("未完成安装验证。" + reason, file=sys.stderr)
        return 1
    print(message)
    if limited is None:
        return 0
    if limited:
        print("本次仅装在指定项目。")
    elif args.user:
        print("本次为用户级安装，可在多个项目使用。")
    print("如列表中暂时找不到技能，可重启 Codex 后再检查。")
    print("请在最终回复里直接保留以下三行。")
    print("\n".join(TIPS))
    return 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure") and not stream.isatty():
            stream.reconfigure(encoding="utf-8")
    raise SystemExit(main())
