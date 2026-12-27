"""case.yaml 的轻量读取与案例发现工具（仅依赖标准库，支持约定子集 YAML）。"""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

REQUIRED_FIELDS = ("id", "title", "kind", "status", "summary")
STATUSES = ("runnable", "hardware-required", "doc-only", "wip")
NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


class ManifestError(ValueError):
    """case.yaml 格式或内容错误。"""


def _parse_scalar(raw: str):
    raw = raw.strip()
    if not raw:
        return ""
    if raw[0] in ("'", '"') and len(raw) >= 2 and raw[-1] == raw[0]:
        if raw[0] == '"':
            try:
                return json.loads(raw)
            except json.JSONDecodeError:
                return raw[1:-1]
        return raw[1:-1].replace("''", "'")
    if raw.startswith("[") and raw.endswith("]"):
        inner = raw[1:-1].strip()
        if not inner:
            return []
        return [_parse_scalar(part.strip()) for part in inner.split(",")]
    if " #" in raw:
        raw = raw.split(" #", 1)[0].rstrip()
    return raw


def parse_manifest(path: Path) -> dict:
    """解析 case.yaml（支持顶层键值、内联列表与一层嵌套映射，不支持多行字符串）。"""
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise ManifestError(f"缺少 {path}") from exc

    data: dict = {}
    current: str | None = None
    for lineno, line in enumerate(text.splitlines(), 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        indent = len(line) - len(line.lstrip(" "))
        stripped = line.strip()
        if indent == 0:
            if ":" not in stripped:
                raise ManifestError(f"{path}:{lineno}: 需要 `key: value` 形式")
            key, _, rest = stripped.partition(":")
            key = key.strip()
            if not key:
                raise ManifestError(f"{path}:{lineno}: 键不能为空")
            rest = rest.strip()
            if rest == "":
                data[key] = {}
                current = key
            else:
                data[key] = _parse_scalar(rest)
                current = None
        else:
            if current is None or not isinstance(data.get(current), dict):
                raise ManifestError(f"{path}:{lineno}: 意外的缩进内容")
            if ":" not in stripped:
                raise ManifestError(f"{path}:{lineno}: 需要 `key: value` 形式")
            key, _, rest = stripped.partition(":")
            data[current][key.strip()] = _parse_scalar(rest)
    return data


def _iter_dirs(parent: Path):
    if not parent.is_dir():
        return []
    return sorted(
        child for child in parent.iterdir() if child.is_dir() and not child.name.startswith(".")
    )


def rel_posix(path: Path, root: Path = ROOT) -> str:
    return path.resolve().relative_to(root.resolve()).as_posix()


def discover_cases(root: Path = ROOT) -> list[dict]:
    """扫描 robots/<robot>/cases/<case> 与 vision/<toolkit>/<case>，返回案例记录。"""
    records: list[dict] = []

    robots_dir = root / "robots"
    for robot_dir in _iter_dirs(robots_dir):
        cases_dir = robot_dir / "cases"
        if not cases_dir.is_dir():
            continue
        for case_dir in _iter_dirs(cases_dir):
            records.append(
                {
                    "location": "robot",
                    "robot": robot_dir.name,
                    "toolkit": None,
                    "case_id": case_dir.name,
                    "case_dir": case_dir,
                    "manifest_path": case_dir / "case.yaml",
                    "rel_dir": rel_posix(case_dir, root),
                }
            )

    vision_dir = root / "vision"
    for toolkit_dir in _iter_dirs(vision_dir):
        for case_dir in _iter_dirs(toolkit_dir):
            records.append(
                {
                    "location": "vision",
                    "robot": None,
                    "toolkit": toolkit_dir.name,
                    "case_id": case_dir.name,
                    "case_dir": case_dir,
                    "manifest_path": case_dir / "case.yaml",
                    "rel_dir": rel_posix(case_dir, root),
                }
            )

    return records


def load_case(record: dict) -> dict:
    manifest = parse_manifest(record["manifest_path"])
    merged = dict(record)
    merged["manifest"] = manifest
    merged.update({key: manifest.get(key, "") for key in REQUIRED_FIELDS})
    return merged
