"""仓库结构与开源合规检查（仅依赖标准库）。

用法：
    python3 tools/check.py
"""

from __future__ import annotations

import re
import subprocess
import sys
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _manifest import (  # noqa: E402
    NAME_RE,
    REQUIRED_FIELDS,
    ROOT,
    STATUSES,
    ManifestError,
    discover_cases,
    load_case,
)

import catalog  # noqa: E402

FORBIDDEN_SUFFIXES = {
    ".pt",
    ".pth",
    ".ckpt",
    ".onnx",
    ".engine",
    ".trt",
    ".tflite",
    ".safetensors",
    ".h5",
}
FORBIDDEN_DIR_PARTS = {"datasets", "runs", "build", "install", "log", "__pycache__", ".pytest_cache"}
TEXT_SUFFIXES = {
    ".md",
    ".py",
    ".sh",
    ".yaml",
    ".yml",
    ".toml",
    ".cfg",
    ".txt",
    ".xml",
    ".service",
    ".json",
    ".rst",
    ".action",
    ".msg",
    ".srv",
}
ALLOWED_ABS_PREFIXES = ("/home/nvidia/xos", "/home/nvidia/greeting-body-motion/greeting_ws")
ABS_PATH_RE = re.compile(r"/(?:home|Users)/[A-Za-z0-9_.-]+(?:/[^\s`\"'<>()]+)?")
LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")
REF_LINK_RE = re.compile(r"^\s*\[[^\]]+\]:\s*(\S+)")
MAX_FILE_BYTES = 10 * 1024 * 1024


def list_repo_files(root: Path) -> list[Path]:
    try:
        out = subprocess.check_output(
            ["git", "-C", str(root), "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
            stderr=subprocess.DEVNULL,
        )
        files = []
        for raw in out.decode("utf-8").split("\0"):
            if not raw:
                continue
            path = root / raw
            if path.is_file():
                files.append(path)
        return sorted(files)
    except (OSError, subprocess.CalledProcessError):
        return sorted(
            path
            for path in root.rglob("*")
            if path.is_file() and ".git" not in path.parts
        )


def check_manifests(root: Path) -> tuple[list[dict], list[str]]:
    errors: list[str] = []
    cases: list[dict] = []

    robots_dir = root / "robots"
    if not robots_dir.is_dir():
        errors.append("缺少 robots/ 目录")
    else:
        for robot_dir in sorted(p for p in robots_dir.iterdir() if p.is_dir() and not p.name.startswith(".")):
            if not (robot_dir / "README.md").is_file():
                errors.append(f"robots/{robot_dir.name}: 缺少 README.md 机型卡")

    vision_dir = root / "vision"
    if not vision_dir.is_dir():
        errors.append("缺少 vision/ 目录")
    else:
        if not (vision_dir / "README.md").is_file():
            errors.append("vision/: 缺少 README.md")
        for toolkit_dir in sorted(
            p for p in vision_dir.iterdir() if p.is_dir() and not p.name.startswith(".")
        ):
            if not (toolkit_dir / "README.md").is_file():
                errors.append(f"vision/{toolkit_dir.name}: 缺少 README.md")

    for record in discover_cases(root):
        try:
            case = load_case(record)
        except ManifestError as exc:
            errors.append(str(exc))
            continue
        cases.append(case)
        manifest = case["manifest"]
        manifest_path = case["manifest_path"].relative_to(root)

        if not (case["case_dir"] / "README.md").is_file():
            errors.append(f"{case['rel_dir']}: 缺少 README.md")
        for field in REQUIRED_FIELDS:
            if not str(manifest.get(field, "")).strip():
                errors.append(f"{manifest_path}: 缺少必需字段 `{field}`")
        if manifest.get("id") != case["case_id"]:
            errors.append(
                f"{manifest_path}: `id` ({manifest.get('id')!r}) 必须与目录名 `{case['case_id']}` 一致"
            )
        if case["case_id"] and not NAME_RE.match(case["case_id"]):
            errors.append(f"{case['rel_dir']}: 目录名必须为 kebab-case")
        kind = str(manifest.get("kind", ""))
        if kind and not NAME_RE.match(kind):
            errors.append(f"{manifest_path}: `kind` 必须为 kebab-case 字符串")
        status = str(manifest.get("status", ""))
        if status and status not in STATUSES:
            errors.append(
                f"{manifest_path}: `status` 必须是 {' / '.join(STATUSES)} 之一，当前为 {status!r}"
            )
        if "robot" in manifest or "robots" in manifest:
            errors.append(f"{manifest_path}: 不要写 `robot`/`robots` 字段，机型归属由目录路径决定")
        entries = manifest.get("entries", {})
        if entries and not isinstance(entries, dict):
            errors.append(f"{manifest_path}: `entries` 应是键值映射")
        elif isinstance(entries, dict):
            for key, value in entries.items():
                if not isinstance(value, str) or not value.strip():
                    errors.append(f"{manifest_path}: `entries.{key}` 应为非空字符串")

    for template_name in ("case-ros2", "vision-yolo", "vision-opencv", "robot"):
        if not (root / "templates" / template_name).is_dir():
            errors.append(f"templates/{template_name}: 模板目录缺失")

    return cases, errors


def check_files(root: Path, files: list[Path]) -> list[str]:
    errors: list[str] = []
    for path in files:
        rel = path.relative_to(root)
        if path.suffix.lower() in FORBIDDEN_SUFFIXES:
            errors.append(f"{rel}: 禁止入库的文件类型 {path.suffix}")
        if FORBIDDEN_DIR_PARTS.intersection(rel.parts):
            errors.append(f"{rel}: 构建产物/数据/训练目录不得入库")
        try:
            if path.stat().st_size > MAX_FILE_BYTES:
                errors.append(f"{rel}: 文件超过 {MAX_FILE_BYTES // (1024 * 1024)} MB，请改用 Release 或外部存储")
        except OSError:
            continue
    return errors


def check_absolute_paths(root: Path, files: list[Path]) -> list[str]:
    errors: list[str] = []
    for path in files:
        if path.suffix.lower() not in TEXT_SUFFIXES:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for lineno, line in enumerate(text.splitlines(), 1):
            for match in ABS_PATH_RE.finditer(line):
                token = match.group(0)
                if token.startswith(ALLOWED_ABS_PREFIXES):
                    continue
                errors.append(
                    f"{path.relative_to(root)}:{lineno}: 出现绝对路径 `{token}`；请改为相对路径或包内定位"
                )
    return errors


def check_markdown_links(root: Path, files: list[Path]) -> list[str]:
    errors: list[str] = []
    for path in files:
        if path.suffix.lower() != ".md" or "templates" in path.relative_to(root).parts:
            continue
        rel = path.relative_to(root)
        in_fence = False
        for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if line.strip().startswith("```"):
                in_fence = not in_fence
                continue
            if in_fence:
                continue
            targets = [m.group(1) for m in LINK_RE.finditer(line)]
            ref = REF_LINK_RE.match(line)
            if ref:
                targets.append(ref.group(1))
            for raw in targets:
                target = raw.strip()
                if target.startswith("<") and ">" in target:
                    target = target[1 : target.index(">")]
                else:
                    target = target.split()[0] if target.split() else ""
                if (
                    not target
                    or target.startswith("#")
                    or "://" in target
                    or target.startswith(("mailto:", "tel:", "data:"))
                ):
                    continue
                target = target.split("#", 1)[0].split("?", 1)[0]
                if not target:
                    continue
                target = urllib.parse.unquote(target)
                if target.startswith("/"):
                    resolved = (root / target.lstrip("/")).resolve()
                else:
                    resolved = (path.parent / target).resolve()
                if not resolved.exists():
                    errors.append(f"{rel}:{lineno}: 失效链接 `{raw.strip()}`")
    return errors


def main() -> int:
    root = ROOT
    if "--root" in sys.argv:
        root = Path(sys.argv[sys.argv.index("--root") + 1]).resolve()

    files = list_repo_files(root)
    cases, errors = check_manifests(root)
    errors.extend(check_files(root, files))
    errors.extend(check_absolute_paths(root, files))
    errors.extend(check_markdown_links(root, files))

    try:
        stale = catalog.update_catalog(root, check=True)
        for path in stale:
            errors.append(f"{path.relative_to(root)}: 案例索引过期，请运行 `python3 tools/catalog.py`")
    except catalog.CatalogError as exc:
        errors.append(str(exc))

    if errors:
        print(f"检查未通过（{len(errors)} 项）：")
        for err in errors:
            print(f"  - {err}")
        return 1

    print(f"检查通过：{len(cases)} 个案例，{len(files)} 个文件。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
