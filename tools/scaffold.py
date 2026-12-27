"""从 templates/ 生成新的机器人案例、视觉案例或机型目录。

用法：
    python3 tools/scaffold.py case <case-id> --robot tianyi25 --kind ros2-deploy
    python3 tools/scaffold.py case <case-id> --toolkit yolo --kind vision-training
    python3 tools/scaffold.py robot <robot-id> --title "机型名称"
"""

from __future__ import annotations

import argparse
import datetime
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _manifest import NAME_RE, ROOT, STATUSES  # noqa: E402

import catalog  # noqa: E402

EXTRA_DIRS = {
    "case-ros2": ["docs", "assets", "scripts", "ros2_ws/src"],
    "vision-yolo": ["docs", "assets", "configs", "scripts", "tests"],
    "vision-opencv": ["docs", "assets", "configs", "scripts", "src", "tests"],
    "robot": ["cases"],
}


class ScaffoldError(RuntimeError):
    """脚手架参数或模板错误。"""


def _validate_name(kind: str, value: str) -> None:
    if not NAME_RE.match(value):
        raise ScaffoldError(f"{kind} 必须是小写 kebab-case（例如 my-case），收到：{value!r}")


def _render(text: str, context: dict[str, str]) -> str:
    for key, value in context.items():
        text = text.replace("{{" + key + "}}", value)
    return text


def _copy_template(template_dir: Path, dest: Path, context: dict[str, str]) -> None:
    if not template_dir.is_dir():
        raise ScaffoldError(f"模板目录不存在：{template_dir}")
    for src in sorted(template_dir.rglob("*")):
        if src.is_dir():
            continue
        rel = src.relative_to(template_dir)
        target = dest / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        if src.suffix in {".png", ".jpg", ".jpeg", ".gif"}:
            target.write_bytes(src.read_bytes())
        else:
            text = src.read_text(encoding="utf-8")
            target.write_text(_render(text, context), encoding="utf-8")


def _ensure_dirs(dest: Path, dirs: list[str]) -> None:
    for name in dirs:
        directory = dest / name
        directory.mkdir(parents=True, exist_ok=True)
        if not any(directory.iterdir()):
            (directory / ".gitkeep").write_text("", encoding="utf-8")


def _refresh_catalog(root: Path) -> None:
    changed = catalog.update_catalog(root)
    for path in changed:
        print(f"已刷新索引：{path.relative_to(root)}")


def _create_case(args, root: Path) -> Path:
    _validate_name("case-id", args.case_id)
    if args.robot and args.toolkit:
        raise ScaffoldError("--robot 与 --toolkit 只能二选一")
    if not args.robot and not args.toolkit:
        raise ScaffoldError("必须指定 --robot <robot-id> 或 --toolkit yolo|opencv")
    if args.status not in STATUSES:
        raise ScaffoldError(f"status 必须是 {' / '.join(STATUSES)} 之一")

    if not args.kind:
        if args.robot:
            kind = "ros2-deploy"
        elif args.toolkit == "yolo":
            kind = "vision-training"
        elif args.toolkit == "opencv":
            kind = "vision-cv"
        else:
            kind = f"vision-{args.toolkit}"
    else:
        kind = args.kind

    context = {
        "CASE_ID": args.case_id,
        "TITLE": args.title or args.case_id,
        "SUMMARY": args.summary or "待补充：一句话说明这个案例做什么",
        "KIND": kind,
        "STATUS": args.status,
        "ROBOT_ID": args.robot or "",
        "TOOLKIT": args.toolkit or "",
        "DATE": datetime.date.today().isoformat(),
    }

    if args.robot:
        _validate_name("robot-id", args.robot)
        robot_dir = root / "robots" / args.robot
        if not (robot_dir / "README.md").is_file():
            raise ScaffoldError(
                f"机型不存在：robots/{args.robot}/README.md；请先运行 "
                f"`python3 tools/scaffold.py robot {args.robot} --title ...`"
            )
        dest = robot_dir / "cases" / args.case_id
        template_name = "case-ros2"
    else:
        _validate_name("toolkit", args.toolkit)
        toolkit_dir = root / "vision" / args.toolkit
        if not (toolkit_dir / "README.md").is_file():
            available = sorted(
                p.name
                for p in (root / "vision").iterdir()
                if p.is_dir() and not p.name.startswith(".")
            ) if (root / "vision").is_dir() else []
            raise ScaffoldError(
                f"视觉工具链不存在：vision/{args.toolkit}/README.md；"
                f"可用工具链：{', '.join(available) or '无'}"
            )
        dest = toolkit_dir / args.case_id
        template_name = f"vision-{args.toolkit}"
        if not (root / "templates" / template_name).is_dir():
            raise ScaffoldError(
                f"缺少工具链模板 templates/{template_name}；"
                "新增工具链时请同时补充对应模板"
            )

    if dest.exists():
        raise ScaffoldError(f"目标目录已存在：{dest.relative_to(root)}")

    _copy_template(root / "templates" / template_name, dest, context)
    _ensure_dirs(dest, EXTRA_DIRS.get(template_name, []))
    print(f"已创建案例：{dest.relative_to(root)}")
    return dest


def _create_robot(args, root: Path) -> Path:
    _validate_name("robot-id", args.robot_id)
    dest = root / "robots" / args.robot_id
    if dest.exists():
        raise ScaffoldError(f"目标目录已存在：{dest.relative_to(root)}")
    context = {
        "ROBOT_ID": args.robot_id,
        "TITLE": args.title or args.robot_id,
        "SUMMARY": args.summary or "待补充：一句话说明这台机器人",
        "DATE": datetime.date.today().isoformat(),
    }
    _copy_template(root / "templates" / "robot", dest, context)
    _ensure_dirs(dest, EXTRA_DIRS.get("robot", []))
    print(f"已创建机型：{dest.relative_to(root)}")
    return dest


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="RobotForge 脚手架")
    parser.add_argument("--root", default=str(ROOT), help="仓库根目录（默认自动定位）")
    sub = parser.add_subparsers(dest="command", required=True)

    case = sub.add_parser("case", help="新增一个机器人案例或视觉案例")
    case.add_argument("case_id", help="案例 id（kebab-case，同时作为目录名）")
    case.add_argument("--robot", help="机型 id；生成到 robots/<robot>/cases/<case-id>/")
    case.add_argument("--toolkit", help="视觉工具链（yolo / opencv）；生成到 vision/<toolkit>/<case-id>/")
    case.add_argument("--kind", default=None, help="案例类型（默认按所在位置推断）")
    case.add_argument("--title", help="案例标题（默认使用 case-id）")
    case.add_argument("--summary", help="一句话说明")
    case.add_argument("--status", default="wip", choices=list(STATUSES), help="案例状态")

    robot = sub.add_parser("robot", help="新增一台机器人（机型层）")
    robot.add_argument("robot_id", help="机型 id（kebab-case）")
    robot.add_argument("--title", help="机型名称")
    robot.add_argument("--summary", help="一句话说明")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    root = Path(args.root).resolve()
    try:
        if args.command == "case":
            _create_case(args, root)
        else:
            _create_robot(args, root)
    except ScaffoldError as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 1
    _refresh_catalog(root)
    print("下一步：编辑 case.yaml / README.md，然后运行 `python3 tools/check.py`。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
