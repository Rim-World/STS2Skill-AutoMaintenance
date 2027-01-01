"""description 目录的字节护栏。"""

from __future__ import annotations

import base64
import difflib
import hashlib
import json
import os
import tempfile
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

from . import __version__
from .errors import DescriptionUsageError

STATE_VERSION = 1
MAX_CHANGED_DIGITS = 10
STATE_DIR_NAME = "mod-auto-release"


@dataclass
class FileReport:
    relative_path: str
    changed_digits: int = 0
    digits_only: bool = True
    unchanged: bool = True


@dataclass
class CheckResult:
    passed: bool
    reports: list[FileReport] = field(default_factory=list)
    issues: list[str] = field(default_factory=list)


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _normalize_path(path: Path) -> str:
    return os.path.normcase(str(path.resolve()))


def _state_digest(mod_root: Path) -> str:
    return hashlib.sha256(_normalize_path(mod_root).encode("utf-8")).hexdigest()[:16]


def default_state_path(mod_root: Path) -> Path:
    """返回该 mod 的默认快照文件路径。"""
    return Path(tempfile.gettempdir()) / STATE_DIR_NAME / f"description-{_state_digest(mod_root)}.json"


def _as_directory(path: Path, label: str) -> Path:
    if not path.exists():
        raise DescriptionUsageError(f"{label}不存在：{path}")
    if not path.is_dir():
        raise DescriptionUsageError(f"{label}不是目录：{path}")
    return path.resolve()


def _validate_state_path(state_path: Path, mod_root: Path) -> Path:
    resolved = state_path.expanduser().resolve()
    try:
        resolved.relative_to(mod_root.resolve())
    except ValueError:
        return resolved
    raise DescriptionUsageError(f"状态文件不得放在目标 mod 目录内：{resolved}")


def _state_path_for(mod_root: Path, state_path: Path | None) -> Path:
    chosen = state_path if state_path is not None else default_state_path(mod_root)
    return _validate_state_path(chosen, mod_root)


def _is_markdown(relative_path: str) -> bool:
    return relative_path.lower().endswith(".md")


def _collect_description_files(description_dir: Path) -> tuple[dict[str, dict[str, Any]], dict[str, bytes]]:
    metadata: dict[str, dict[str, Any]] = {}
    contents: dict[str, bytes] = {}
    for path in sorted(description_dir.rglob("*")):
        if not path.is_file():
            continue
        relative = path.relative_to(description_dir).as_posix()
        try:
            data = path.read_bytes()
        except OSError as exc:
            raise DescriptionUsageError(f"无法读取 description 文件：{path}（{exc}）") from exc
        entry: dict[str, Any] = {"size": len(data), "sha256": _sha256(data)}
        if _is_markdown(relative):
            entry["content_b64"] = base64.b64encode(data).decode("ascii")
            contents[relative] = data
        metadata[relative] = entry
    return metadata, contents


def snapshot(mod_root_value: str | Path, state_path_value: str | Path | None = None) -> tuple[Path, int, int]:
    """保存 description 快照；返回 (状态文件路径, 文件总数, .md 文件数)。"""
    mod_root = _as_directory(Path(mod_root_value), "目标 mod 目录")
    description_dir = _as_directory(mod_root / "description", "description 目录")
    state_path = _state_path_for(mod_root, Path(state_path_value) if state_path_value is not None else None)
    metadata, _contents = _collect_description_files(description_dir)
    payload = {
        "version": STATE_VERSION,
        "script_version": __version__,
        "mod_root": str(mod_root),
        "description_dir": "description",
        "created_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "files": metadata,
    }
    try:
        state_path.parent.mkdir(parents=True, exist_ok=True)
        state_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    except OSError as exc:
        raise DescriptionUsageError(f"无法写入快照文件：{state_path}（{exc}）") from exc
    markdown_count = sum(1 for name in metadata if _is_markdown(name))
    return state_path, len(metadata), markdown_count


def _load_state(mod_root: Path, state_path: Path) -> dict[str, Any]:
    if not state_path.is_file():
        raise DescriptionUsageError(
            f"找不到 description 快照：{state_path}。请先运行 description snapshot。"
        )
    try:
        payload = json.loads(state_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise DescriptionUsageError(f"无法读取 description 快照：{state_path}（{exc}）") from exc
    if not isinstance(payload, dict) or payload.get("version") != STATE_VERSION:
        raise DescriptionUsageError(f"快照版本不受支持：{state_path}")
    stored_root = payload.get("mod_root")
    if not isinstance(stored_root, str) or _normalize_path(Path(stored_root)) != _normalize_path(mod_root):
        raise DescriptionUsageError("快照对应的目标 mod 路径与当前 --mod-root 不一致")
    if payload.get("description_dir") != "description":
        raise DescriptionUsageError("快照中的 description 目录记录不受支持")
    if not isinstance(payload.get("files"), dict):
        raise DescriptionUsageError("快照文件内容不完整")
    return payload


def _digits_only(data: bytes) -> bytes:
    return bytes(value for value in data if 48 <= value <= 57)


def _without_digits(data: bytes) -> bytes:
    return bytes(value for value in data if not (48 <= value <= 57))


def changed_digit_count(old_digits: bytes, new_digits: bytes) -> int:
    """计算两组数字序列的最小差异块大小，替换计较长一侧，插入删除按实际数量。"""
    matcher = difflib.SequenceMatcher(None, old_digits, new_digits, autojunk=False)
    changed = 0
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag != "equal":
            changed += max(i2 - i1, j2 - j1)
    return changed


def check(mod_root_value: str | Path, state_path_value: str | Path | None = None) -> CheckResult:
    """对照最近一次快照检查 description 改动。"""
    mod_root = _as_directory(Path(mod_root_value), "目标 mod 目录")
    state_path = _state_path_for(mod_root, Path(state_path_value) if state_path_value is not None else None)
    payload = _load_state(mod_root, state_path)
    old_files: dict[str, dict[str, Any]] = payload["files"]
    description_dir = mod_root / "description"
    issues: list[str] = []
    reports: list[FileReport] = []
    if not description_dir.is_dir():
        return CheckResult(passed=False, issues=["description 目录不存在"])

    new_metadata, new_contents = _collect_description_files(description_dir)
    old_names = set(old_files)
    new_names = set(new_metadata)
    for name in sorted(new_names - old_names):
        issues.append(f"文件新增：description/{name}")
    for name in sorted(old_names - new_names):
        issues.append(f"文件删除：description/{name}")

    for name in sorted(old_names & new_names):
        old_entry = old_files[name]
        new_entry = new_metadata[name]
        if not _is_markdown(name):
            if old_entry.get("sha256") != new_entry.get("sha256"):
                issues.append(f"非 .md 文件被修改：description/{name}")
            continue

        old_content_b64 = old_entry.get("content_b64")
        if not isinstance(old_content_b64, str):
            raise DescriptionUsageError(f"快照缺少 .md 内容：description/{name}")
        try:
            old_content = base64.b64decode(old_content_b64, validate=True)
        except (ValueError, TypeError) as exc:
            raise DescriptionUsageError(f"快照中的 .md 内容损坏：description/{name}") from exc
        new_content = new_contents[name]
        unchanged = old_content == new_content
        skeleton_same = _without_digits(old_content) == _without_digits(new_content)
        changed = changed_digit_count(_digits_only(old_content), _digits_only(new_content))
        reports.append(FileReport(name, changed, skeleton_same, unchanged))
        if not skeleton_same:
            issues.append(
                f"description/{name} 出现非数字字节改动（只允许修改版本号数字）"
            )
        if changed > MAX_CHANGED_DIGITS:
            issues.append(
                f"description/{name} 数字改动 {changed} 字节，超过 {MAX_CHANGED_DIGITS} 字节上限"
            )
    return CheckResult(passed=not issues, reports=reports, issues=issues)
