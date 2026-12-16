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

# Always include both next steps in a successful, user-visible receipt.
TIPS = (
    "项目结束时，在原对话里主动发「总结一下项目」。如果技能没有自动触发，就点选 maintain-ai-preferences，再发这句话。",
    "以前的项目也能马上用。只要旧聊天还能继续、关键记录还在，就可以逐个回到旧项目的原对话，各发一次「总结一下项目」。先挑一个反复改过的试试。",
    "小结默认留在对话里。核对后，把有用的几行带到下一次对话，或另存为自己的 Markdown 笔记。",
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


def write_new(target, expected):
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
    if args.verify is not None:
        target = args.verify.expanduser()
        if target.name != NAME or target.resolve() == SOURCE:
            raise InstallError("请提供独立的已安装技能目录，不要选择源码目录。")
        verify(target, expected)
        return "已核对目标目录的全部技能文件，与此版本一致。", False

    root = Path.home() if args.user else args.project.expanduser()
    if not root.is_dir() or is_link(root):
        raise InstallError("请选择一个已存在的普通目录。")
    parent = root / ".agents" / "skills"
    if is_link(parent.parent) or is_link(parent):
        raise InstallError("技能目录含链接，请手动核对目标后安装。")
    target = parent / NAME
    # Avoid installing a second copy over a Codex-specific installation.
    codex = Path(os.environ.get("CODEX_HOME") or (Path.home() / ".codex"))
    other = codex / "skills" / NAME
    if args.user and other.resolve() != target.resolve() and os.path.lexists(other):
        raise InstallError("另一个 Codex 技能目录已有同名技能，未重复安装。请先核对版本。")
    if os.path.lexists(target):
        verify(target, expected)
        return "同一版本已存在，已复核文件，未重复安装。", not args.user
    write_new(target, expected)
    return "技能文件安装完成，已逐一回读核对。", not args.user


def main():
    parser = argparse.ArgumentParser(description="离线安装或核对 Maintain AI Preferences。")
    scope = parser.add_mutually_exclusive_group(required=True)
    scope.add_argument("--user", action="store_true", help="给当前用户的多个 Codex 项目使用")
    scope.add_argument("--project", type=Path, metavar="DIR", help="仅用于指定项目")
    scope.add_argument("--verify", type=Path, metavar="SKILL_DIR", help="只读核对已安装目录")
    args = parser.parse_args()
    try:
        message, limited = run(args)
    except (InstallError, OSError, UnicodeError, RuntimeError) as err:
        reason = str(err) if isinstance(err, InstallError) else "无法完成文件核对，请检查权限和目录。"
        print("未完成安装验证。" + reason, file=sys.stderr)
        return 1
    print(message)
    if limited:
        print("本次仅装在指定项目。其他旧项目也要能选到该技能，才能在那里使用。")
    print("请将以下两条用法直接告诉用户。")
    print("1. " + TIPS[0])
    print("2. " + TIPS[1])
    print(TIPS[2])
    print("如果暂时看不到技能，请重启 Codex 后检查技能列表。")
    return 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure") and not stream.isatty():
            stream.reconfigure(encoding="utf-8")
    raise SystemExit(main())
