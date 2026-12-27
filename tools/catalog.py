"""扫描 case.yaml，自动生成并校验各 README 中的案例索引表。

用法：
    python3 tools/catalog.py           # 写入最新索引
    python3 tools/catalog.py --check   # 只检查索引是否最新
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _manifest import ROOT, discover_cases, load_case  # noqa: E402

START_MARKER = "<!-- catalog:start -->"
END_MARKER = "<!-- catalog:end -->"


class CatalogError(RuntimeError):
    """catalog 标记缺失或案例清单无效。"""


def _cell(value) -> str:
    return str(value).replace("|", "\\|").strip()


def _table(headers: list[str], rows: list[list[str]]) -> str:
    if not rows:
        return "_暂无案例。_"
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]
    lines.extend("| " + " | ".join(_cell(cell) for cell in row) + " |" for row in rows)
    return "\n".join(lines)


def _case_link(rel: str, case_id: str) -> str:
    return f"[`{case_id}`]({rel})"


def _collect(root: Path):
    cases = []
    for record in discover_cases(root):
        case = load_case(record)
        cases.append(case)
    robot_cases = sorted(
        (c for c in cases if c["location"] == "robot"),
        key=lambda c: (c["robot"], c["case_id"]),
    )
    vision_cases = sorted(
        (c for c in cases if c["location"] == "vision"),
        key=lambda c: (c["toolkit"], c["case_id"]),
    )
    return cases, robot_cases, vision_cases


def _blocks(root: Path) -> dict[Path, str]:
    _, robot_cases, vision_cases = _collect(root)
    all_cases = sorted(
        robot_cases + vision_cases,
        key=lambda c: (
            0 if c["location"] == "robot" else 1,
            c["robot"] or c["toolkit"],
            c["case_id"],
        ),
    )

    blocks: dict[Path, str] = {}

    root_readme = root / "README.md"
    if root_readme.exists():
        rows = []
        for c in all_cases:
            owner = f"robots/{c['robot']}" if c["location"] == "robot" else f"vision/{c['toolkit']}"
            rel = Path(c["rel_dir"]) / "README.md"
            rows.append(
                [
                    f"`{owner}`",
                    _case_link(rel.as_posix(), c["case_id"]),
                    f"`{c['kind']}`",
                    f"`{c['status']}`",
                    c["summary"],
                ]
            )
        blocks[root_readme] = _table(["归属", "案例", "类型", "状态", "说明"], rows)

    robots_readme = root / "robots" / "README.md"
    if robots_readme.exists():
        rows = [
            [
                f"`{c['robot']}`",
                _case_link(f"{c['robot']}/cases/{c['case_id']}/README.md", c["case_id"]),
                f"`{c['kind']}`",
                f"`{c['status']}`",
                c["summary"],
            ]
            for c in robot_cases
        ]
        blocks[robots_readme] = _table(["机型", "案例", "类型", "状态", "说明"], rows)
    if (root / "robots").is_dir():
        for robot_dir in sorted((root / "robots").iterdir()):
            if not robot_dir.is_dir() or robot_dir.name.startswith("."):
                continue
            readme = robot_dir / "README.md"
            if not readme.exists():
                continue
            rows = [
                [
                    _case_link(f"cases/{c['case_id']}/README.md", c["case_id"]),
                    f"`{c['kind']}`",
                    f"`{c['status']}`",
                    c["summary"],
                ]
                for c in robot_cases
                if c["robot"] == robot_dir.name
            ]
            blocks[readme] = _table(["案例", "类型", "状态", "说明"], rows)

    vision_readme = root / "vision" / "README.md"
    if vision_readme.exists():
        rows = [
            [
                f"`{c['toolkit']}`",
                _case_link(f"{c['toolkit']}/{c['case_id']}/README.md", c["case_id"]),
                f"`{c['kind']}`",
                f"`{c['status']}`",
                c["summary"],
            ]
            for c in vision_cases
        ]
        blocks[vision_readme] = _table(["工具链", "案例", "类型", "状态", "说明"], rows)

    if (root / "vision").is_dir():
        for toolkit in sorted((root / "vision").iterdir()):
            if not toolkit.is_dir() or toolkit.name.startswith("."):
                continue
            readme = toolkit / "README.md"
            if not readme.exists():
                continue
            rows = [
                [
                    _case_link(f"{c['case_id']}/README.md", c["case_id"]),
                    f"`{c['kind']}`",
                    f"`{c['status']}`",
                    c["summary"],
                ]
                for c in vision_cases
                if c["toolkit"] == toolkit.name
            ]
            blocks[readme] = _table(["案例", "类型", "状态", "说明"], rows)

    return blocks


def _with_block(text: str, block: str, path: Path) -> str:
    if START_MARKER not in text or END_MARKER not in text:
        raise CatalogError(f"{path}: 缺少 `{START_MARKER}` / `{END_MARKER}` 标记")
    start = text.index(START_MARKER) + len(START_MARKER)
    end = text.index(END_MARKER, start)
    return f"{text[:start]}\n{block.rstrip()}\n{text[end:]}"


def update_catalog(root: Path = ROOT, check: bool = False) -> list[Path]:
    """刷新（或检查）所有 README 索引块；返回发生/存在差异的文件列表。"""
    changed: list[Path] = []
    for path, block in _blocks(root).items():
        old = path.read_text(encoding="utf-8")
        new = _with_block(old, block, path)
        if new != old:
            changed.append(path)
            if not check:
                path.write_text(new, encoding="utf-8")
    return changed


def main() -> int:
    root = ROOT
    if "--root" in sys.argv:
        root = Path(sys.argv[sys.argv.index("--root") + 1]).resolve()
    if "--check" in sys.argv:
        changed = update_catalog(root, check=True)
        if changed:
            print("下列 README 的案例索引不是最新，请运行 `python3 tools/catalog.py`：")
            for path in changed:
                print(f"  - {path.relative_to(root)}")
            return 1
        print("案例索引已是最新。")
        return 0
    changed = update_catalog(root)
    if changed:
        print("已更新案例索引：")
        for path in changed:
            print(f"  - {path.relative_to(root)}")
    else:
        print("案例索引无变化。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
