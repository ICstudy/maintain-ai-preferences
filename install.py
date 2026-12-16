"""Optional offline installer. Only copies the named skill after an explicit choice."""
import argparse
import os
from pathlib import Path
import stat
import sys

NAME = "maintain-ai-preferences"
SOURCE = Path(__file__).resolve().parent / "skills" / NAME
FILES = ("LICENSE", "agents/openai.yaml", "references/records.md",
         "references/review.md", "SKILL.md")

# The same three-line receipt is shown in the two installation guides.
TIPS = (
    "新项目结束时，在原对话发「总结一下项目」。没触发时，点选 maintain-ai-preferences 再发。",
    "以前的项目也能用。只要旧聊天能继续、关键记录还在、该项目能用这个技能，就逐个回到原对话，各发一次「总结一下项目」。",
    "小结默认留在对话里，不会自动写入记忆库。可以把有用的几行带到下次对话。",
)


class InstallError(Exception):
    pass


def is_link(path):
    if path.is_symlink():
        return True
    if not path.exists():
        return False
    return bool(getattr(path.lstat(), "st_file_attributes", 0)
                & stat.FILE_ATTRIBUTE_REPARSE_POINT)


def payload(root):
    if is_link(root) or not root.is_dir():
        raise InstallError("找不到完整技能目录，或目录是链接。请检查所选位置。")
    result = {}
    for name in FILES:
        p = root / name
        if (is_link(p.parent) or is_link(p) or not p.is_file()
                or not 0 < p.stat().st_size <= 262144):
            raise InstallError("技能文件缺失或格式异常，请检查 " + name)
        result[name] = p.read_bytes()
    return result


def verify(target, expected):
    if payload(target) != expected:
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
                files.append(path)
                stream.write(expected[name])
        verify(target, expected)
        check_conflicts(target, locations)
    except BaseException:
        # Clean up only what this invocation created, never a pre-existing directory.
        for path in reversed(files):
            try:
                path.unlink()
            except OSError:
                pass
        for path in reversed(directories):
            try:
                path.rmdir()
            except OSError:
                pass
        raise


def run(args):
    expected = payload(SOURCE)
    skill = expected["SKILL.md"].decode("utf-8")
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
    parser = argparse.ArgumentParser(description="离线安装或核对 Maintain AI Preferences。")
    scope = parser.add_mutually_exclusive_group(required=True)
    scope.add_argument("--user", action="store_true", help="给当前用户的多个 Codex 项目使用")
    scope.add_argument("--project", type=Path, metavar="DIR", help="仅用于指定项目")
    scope.add_argument("--verify", type=Path, metavar="SKILL_DIR", help="只读核对已安装目录")
    parser.add_argument("--check", action="store_true", help="只查常用范围是否冲突，不安装")
    args = parser.parse_args()
    if args.verify is not None and args.check:
        parser.error("--check 仅与 --user 或 --project 配合使用。")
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
