"""比较两个完整参考快照，生成可读的版本差异报告。"""

from __future__ import annotations

import hashlib
import json
import os
import re
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import Iterable

from .snapshots import SnapshotCheck, check_snapshot
from .versions import normalize_version


STATUS_LABELS = {"complete": "完整", "partial": "部分", "missing": "缺失"}
MOD_IGNORED_DIRS = {
    "bin",
    "obj",
    ".git",
    ".godot",
    ".vs",
    "node_modules",
    "packages",
    "tmp",
    "__pycache__",
}
MOD_SCAN_SUFFIXES = {".cs", ".json", ".tscn", ".tres", ".csproj", ".cfg", ".gd"}
IDENT_RE = re.compile(r"\b[A-Za-z_][A-Za-z0-9_]*\b")
STRING_LITERAL_RE = re.compile(r'"([^"\r\n]{2,200})"')
RES_PATH_RE = re.compile(r'res://([^\s"\'`<>]+)')


class DiffBlockedError(Exception):
    """输入快照不满足比较条件。"""


class ReportOutputError(Exception):
    """差异报告的输出路径不可用。"""


@dataclass
class FileDiff:
    added: list[str] = field(default_factory=list)
    removed: list[str] = field(default_factory=list)
    changed: list[str] = field(default_factory=list)
    unchanged: int = 0

    @property
    def total_changes(self) -> int:
        return len(self.added) + len(self.removed) + len(self.changed)


@dataclass(frozen=True)
class LocalizationKey:
    locale: str
    table: str
    key: str

    @property
    def label(self) -> str:
        prefix = f"{self.locale}/{self.table}" if self.locale else self.table
        return f"{prefix} :: {self.key}"


@dataclass
class LocalizationDiff:
    added: list[LocalizationKey] = field(default_factory=list)
    removed: list[LocalizationKey] = field(default_factory=list)
    changed: list[LocalizationKey] = field(default_factory=list)
    unchanged_keys: int = 0
    compared_tables: int = 0
    ignored_non_json_files: int = 0
    errors: list[str] = field(default_factory=list)

    @property
    def total_changes(self) -> int:
        return len(self.added) + len(self.removed) + len(self.changed)


@dataclass(frozen=True)
class ResourceSizeChange:
    path: str
    old_bytes: int
    new_bytes: int


@dataclass
class ResourceDiff:
    added: list[str] = field(default_factory=list)
    removed: list[str] = field(default_factory=list)
    changed: list[ResourceSizeChange] = field(default_factory=list)
    unchanged: int = 0
    errors: list[str] = field(default_factory=list)

    @property
    def total_changes(self) -> int:
        return len(self.added) + len(self.removed) + len(self.changed)


@dataclass(frozen=True)
class ModFilterSummary:
    mod_root: Path
    scan_root: Path
    scanned_files: int
    total_source_changes: int
    total_localization_changes: int
    total_resource_changes: int


@dataclass
class DiffReport:
    snapshot_root: Path
    from_version: str
    to_version: str
    from_path: Path
    to_path: Path
    sources: FileDiff
    localization: LocalizationDiff
    resources: ResourceDiff
    source_errors: list[str] = field(default_factory=list)
    mod_filter: ModFilterSummary | None = None

    @property
    def errors(self) -> list[str]:
        return [*self.source_errors, *self.localization.errors, *self.resources.errors]

    @property
    def exit_code(self) -> int:
        return 0 if not self.errors else 4


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _hash_sources(root: Path) -> tuple[dict[str, str], list[str]]:
    hashes: dict[str, str] = {}
    errors: list[str] = []
    for directory, dirnames, filenames in os.walk(root, followlinks=False):
        dirnames.sort()
        filenames.sort()
        current = Path(directory)
        for name in filenames:
            if not name.lower().endswith(".cs"):
                continue
            path = current / name
            relative = path.relative_to(root).as_posix()
            try:
                hashes[relative] = _sha256_file(path)
            except OSError as exc:
                errors.append(f"源码读取失败：decompiled/{relative}（{exc}）")
    return hashes, errors


def _compare_sources(
    old_root: Path, new_root: Path
) -> tuple[FileDiff, list[str]]:
    old_hashes, old_errors = _hash_sources(old_root)
    new_hashes, new_errors = _hash_sources(new_root)
    old_keys = set(old_hashes)
    new_keys = set(new_hashes)
    added = sorted(new_keys - old_keys)
    removed = sorted(old_keys - new_keys)
    changed = sorted(
        key
        for key in old_keys & new_keys
        if old_hashes[key] != new_hashes[key]
    )
    unchanged = len(old_keys & new_keys) - len(changed)
    return FileDiff(added=added, removed=removed, changed=changed, unchanged=unchanged), [
        *old_errors,
        *new_errors,
    ]


def _flatten_json(value: object, prefix: str, output: dict[str, object]) -> None:
    if isinstance(value, dict):
        for key, child in value.items():
            nested = f"{prefix}.{key}" if prefix else str(key)
            _flatten_json(child, nested, output)
    else:
        output[prefix] = value


def _load_localization(path: Path) -> tuple[dict[str, object] | None, str | None]:
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        return None, f"{type(exc).__name__}: {exc}"
    if not isinstance(data, dict):
        return None, "本地化表的顶层不是 JSON 对象"
    flattened: dict[str, object] = {}
    _flatten_json(data, "", flattened)
    return flattened, None


def _localization_files(root: Path) -> tuple[dict[str, Path], list[str]]:
    files: dict[str, Path] = {}
    other: list[str] = []
    if not root.is_dir():
        return files, other
    for directory, dirnames, filenames in os.walk(root, followlinks=False):
        dirnames.sort()
        for name in sorted(filenames):
            path = Path(directory) / name
            relative = path.relative_to(root).as_posix()
            if name.lower().endswith(".json"):
                files[relative] = path
            else:
                other.append(relative)
    return files, other


def _localization_key(relative: str, key: str) -> LocalizationKey:
    parts = relative.split("/", 1)
    if len(parts) == 1:
        return LocalizationKey(locale="", table=parts[0], key=key)
    return LocalizationKey(locale=parts[0], table=parts[1], key=key)


def _compare_localization(
    old_root: Path, new_root: Path
) -> LocalizationDiff:
    old_files, old_other = _localization_files(old_root)
    new_files, new_other = _localization_files(new_root)
    result = LocalizationDiff(
        compared_tables=len(set(old_files) | set(new_files)),
        ignored_non_json_files=len(set(old_other) | set(new_other)),
    )
    for relative in sorted(set(old_files) | set(new_files)):
        old_data: dict[str, object] | None = {}
        new_data: dict[str, object] | None = {}
        if relative in old_files:
            old_data, old_error = _load_localization(old_files[relative])
            if old_error is not None:
                result.errors.append(
                    f"本地化 JSON 无法解析：localization/{relative}（{old_error}）"
                )
        if relative in new_files:
            new_data, new_error = _load_localization(new_files[relative])
            if new_error is not None:
                result.errors.append(
                    f"本地化 JSON 无法解析：localization/{relative}（{new_error}）"
                )
        if old_data is None or new_data is None:
            continue
        old_keys = set(old_data)
        new_keys = set(new_data)
        for key in sorted(new_keys - old_keys):
            result.added.append(_localization_key(relative, key))
        for key in sorted(old_keys - new_keys):
            result.removed.append(_localization_key(relative, key))
        for key in sorted(old_keys & new_keys):
            if old_data[key] != new_data[key]:
                result.changed.append(_localization_key(relative, key))
            else:
                result.unchanged_keys += 1
    return result


def _parse_filelist(path: Path) -> tuple[dict[str, int] | None, list[str]]:
    entries: dict[str, int] = {}
    errors: list[str] = []
    try:
        text = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError) as exc:
        return None, [f"filelist.txt 读取失败：{path}（{exc}）"]
    for line_number, line in enumerate(text.splitlines(), start=1):
        if not line.strip():
            continue
        if "\t" not in line:
            preview = line if len(line) <= 120 else line[:117] + "..."
            errors.append(
                f"filelist.txt 第 {line_number} 行格式错误（缺少制表符）：{preview!r}"
            )
            continue
        raw_path, raw_size = line.rsplit("\t", 1)
        if not raw_path:
            errors.append(f"filelist.txt 第 {line_number} 行的路径为空。")
            continue
        try:
            size = int(raw_size.strip())
            if size < 0:
                raise ValueError("字节数不能为负")
        except ValueError:
            errors.append(
                f"filelist.txt 第 {line_number} 行的字节数不是非负整数：{raw_size!r}"
            )
            continue
        if raw_path in entries and entries[raw_path] != size:
            errors.append(
                f"filelist.txt 第 {line_number} 行的路径重复且字节数矛盾："
                f"{raw_path!r}（{entries[raw_path]} 与 {size}）"
            )
            continue
        entries[raw_path] = size
    return entries, errors


def _compare_resources(old_path: Path, new_path: Path) -> ResourceDiff:
    old_data, old_errors = _parse_filelist(old_path)
    new_data, new_errors = _parse_filelist(new_path)
    result = ResourceDiff(errors=[*old_errors, *new_errors])
    if old_data is None or new_data is None:
        return result
    old_keys = set(old_data)
    new_keys = set(new_data)
    result.added = sorted(new_keys - old_keys)
    result.removed = sorted(old_keys - new_keys)
    result.changed = [
        ResourceSizeChange(path=key, old_bytes=old_data[key], new_bytes=new_data[key])
        for key in sorted(old_keys & new_keys)
        if old_data[key] != new_data[key]
    ]
    result.unchanged = sum(
        1 for key in old_keys & new_keys if old_data[key] == new_data[key]
    )
    return result


def _blocked_message(
    old_check: SnapshotCheck, new_check: SnapshotCheck
) -> str:
    lines = ["以下输入未通过完整快照检查，因此没有比较："]
    for label, status in (("旧版本", old_check), ("新版本", new_check)):
        if status.status != "complete":
            lines.append(
                f"  - {label} {status.version}："
                f"{STATUS_LABELS.get(status.status, status.status)}（{status.status}）"
                f"；{status.path}"
            )
            lines.extend(f"    {issue}" for issue in status.issues)
    return "\n".join(lines)


@dataclass(frozen=True)
class _ModSignals:
    mod_root: Path
    scan_root: Path
    scanned_files: int
    identifiers: set[str]
    string_literals: set[str]
    resource_paths: set[str]
    combined_text: str


def _collect_mod_signals(raw_mod_root: str | Path) -> _ModSignals:
    mod_root = Path(raw_mod_root).expanduser().resolve()
    if not mod_root.exists() or not mod_root.is_dir():
        raise ValueError(f"--mod-root 指定的目录不存在或不是目录：{mod_root}")
    scan_root = mod_root / "9.SRC"
    if not scan_root.is_dir():
        scan_root = mod_root

    identifiers: set[str] = set()
    string_literals: set[str] = set()
    resource_paths: set[str] = set()
    chunks: list[str] = []
    scanned_files = 0

    for directory, dirnames, filenames in os.walk(scan_root, topdown=True, followlinks=False):
        dirnames[:] = sorted(
            name for name in dirnames if name.lower() not in MOD_IGNORED_DIRS
        )
        current = Path(directory)
        for name in sorted(filenames):
            path = current / name
            suffix = path.suffix.lower()
            if suffix not in MOD_SCAN_SUFFIXES:
                continue
            try:
                if path.stat().st_size > 2_000_000:
                    continue
                text = path.read_text(encoding="utf-8-sig", errors="replace")
            except OSError:
                continue
            scanned_files += 1
            chunks.append(text)
            if suffix == ".cs":
                identifiers.update(IDENT_RE.findall(text))
            string_literals.update(STRING_LITERAL_RE.findall(text))
            for match in RES_PATH_RE.findall(text):
                cleaned = match.lstrip("/")
                if cleaned:
                    resource_paths.add(cleaned)

    return _ModSignals(
        mod_root=mod_root,
        scan_root=scan_root,
        scanned_files=scanned_files,
        identifiers=identifiers,
        string_literals=string_literals,
        resource_paths=resource_paths,
        combined_text="\n".join(chunks),
    )


def _source_matches_mod(relative_cs: str, signals: _ModSignals) -> bool:
    stem = PurePosixPath(relative_cs).stem
    base_name = stem.split("`", 1)[0]
    return base_name in signals.identifiers or stem in signals.identifiers


def _localization_matches_mod(item: LocalizationKey, signals: _ModSignals) -> bool:
    if item.key in signals.string_literals:
        return True
    if len(item.key) >= 4 and item.key in signals.combined_text:
        return True
    return False


def _resource_matches_mod(resource_path: str, signals: _ModSignals) -> bool:
    cleaned = resource_path.lstrip("/")
    if cleaned in signals.resource_paths:
        return True
    if len(cleaned) >= 6 and cleaned in signals.combined_text:
        return True
    return False


def _apply_mod_filter(
    sources: FileDiff,
    localization: LocalizationDiff,
    resources: ResourceDiff,
    signals: _ModSignals,
) -> tuple[FileDiff, LocalizationDiff, ResourceDiff, ModFilterSummary]:
    summary = ModFilterSummary(
        mod_root=signals.mod_root,
        scan_root=signals.scan_root,
        scanned_files=signals.scanned_files,
        total_source_changes=sources.total_changes,
        total_localization_changes=localization.total_changes,
        total_resource_changes=resources.total_changes,
    )
    filtered_sources = FileDiff(
        added=[item for item in sources.added if _source_matches_mod(item, signals)],
        removed=[item for item in sources.removed if _source_matches_mod(item, signals)],
        changed=[item for item in sources.changed if _source_matches_mod(item, signals)],
        unchanged=sources.unchanged,
    )
    filtered_localization = LocalizationDiff(
        added=[item for item in localization.added if _localization_matches_mod(item, signals)],
        removed=[item for item in localization.removed if _localization_matches_mod(item, signals)],
        changed=[item for item in localization.changed if _localization_matches_mod(item, signals)],
        unchanged_keys=localization.unchanged_keys,
        compared_tables=localization.compared_tables,
        ignored_non_json_files=localization.ignored_non_json_files,
        errors=list(localization.errors),
    )
    filtered_resources = ResourceDiff(
        added=[item for item in resources.added if _resource_matches_mod(item, signals)],
        removed=[item for item in resources.removed if _resource_matches_mod(item, signals)],
        changed=[item for item in resources.changed if _resource_matches_mod(item.path, signals)],
        unchanged=resources.unchanged,
        errors=list(resources.errors),
    )
    return filtered_sources, filtered_localization, filtered_resources, summary


def compare_snapshots(
    snapshot_root: Path,
    old_version: str,
    new_version: str,
    *,
    mod_root: str | Path | None = None,
) -> DiffReport:
    """比较两个完整快照；快照不完整时不读取任何差异内容。"""

    old = normalize_version(old_version)
    new = normalize_version(new_version)
    signals = _collect_mod_signals(mod_root) if mod_root is not None else None
    old_check = check_snapshot(snapshot_root, old)
    new_check = check_snapshot(snapshot_root, new)
    if old_check.status != "complete" or new_check.status != "complete":
        raise DiffBlockedError(_blocked_message(old_check, new_check))

    old_path = old_check.path
    new_path = new_check.path
    sources, source_errors = _compare_sources(
        old_path / "decompiled", new_path / "decompiled"
    )
    localization = _compare_localization(
        old_path / "localization", new_path / "localization"
    )
    resources = _compare_resources(
        old_path / "filelist.txt", new_path / "filelist.txt"
    )
    mod_filter: ModFilterSummary | None = None
    if signals is not None:
        sources, localization, resources, mod_filter = _apply_mod_filter(
            sources, localization, resources, signals
        )
    return DiffReport(
        snapshot_root=snapshot_root.resolve(),
        from_version=old,
        to_version=new,
        from_path=old_path,
        to_path=new_path,
        sources=sources,
        localization=localization,
        resources=resources,
        source_errors=source_errors,
        mod_filter=mod_filter,
    )


def _counts_lines(report: DiffReport) -> list[str]:
    source = report.sources
    localization = report.localization
    resources = report.resources
    mod_filter = report.mod_filter
    if mod_filter is not None:
        return [
            f"源码（筛选命中 / 全量变更：{source.total_changes} / {mod_filter.total_source_changes}）："
            f"新增 {len(source.added)}，删除 {len(source.removed)}，变化 {len(source.changed)}",
            f"本地化（筛选命中 / 全量变更：{localization.total_changes} / {mod_filter.total_localization_changes}）："
            f"新增键 {len(localization.added)}，删除键 {len(localization.removed)}，"
            f"值变化 {len(localization.changed)}；比较表文件 {localization.compared_tables} 个，"
            f"忽略非 JSON 文件 {localization.ignored_non_json_files} 个",
            f"资源（筛选命中 / 全量变更：{resources.total_changes} / {mod_filter.total_resource_changes}）："
            f"新增 {len(resources.added)}，删除 {len(resources.removed)}，大小变化 {len(resources.changed)}",
        ]
    return [
        f"源码：新增 {len(source.added)}，删除 {len(source.removed)}，"
        f"变化 {len(source.changed)}，未变化 {source.unchanged}",
        f"本地化：新增键 {len(localization.added)}，删除键 {len(localization.removed)}，"
        f"值变化 {len(localization.changed)}，未变化键 {localization.unchanged_keys}；"
        f"比较表文件 {localization.compared_tables} 个，"
        f"忽略非 JSON 文件 {localization.ignored_non_json_files} 个",
        f"资源：新增 {len(resources.added)}，删除 {len(resources.removed)}，"
        f"大小变化 {len(resources.changed)}，未变化 {resources.unchanged}",
    ]


def _append_section(
    lines: list[str],
    title: str,
    entries: Iterable[str],
    *,
    empty_text: str = "无",
) -> None:
    values = list(entries)
    lines.append(title)
    if values:
        lines.extend(f"  {value}" for value in values)
    else:
        lines.append(f"  {empty_text}")


def render_diff(report: DiffReport) -> str:
    """生成包含全部差异项和解析错误的完整中文报告。"""

    errors = report.errors
    if errors:
        conclusion = f"比较完成，但发现 {len(errors)} 个读取或解析错误。结果不完整。"
    else:
        conclusion = "比较完成。差异清单只说明文件和键的变化，不代表兼容性结论。"
    lines = [
        "版本差异报告",
        f"旧版本：{report.from_version}",
        f"新版本：{report.to_version}",
        f"旧快照：{report.from_path}",
        f"新快照：{report.to_path}",
    ]
    if report.mod_filter is not None:
        lines.append(
            f"筛选目标：{report.mod_filter.mod_root}"
            f"（扫描 {report.mod_filter.scan_root}，共 {report.mod_filter.scanned_files} 个文件）"
        )
    lines.extend(
        [
            f"结论：{conclusion}",
            "",
            "统计：",
            *(f"  - {line}" for line in _counts_lines(report)),
            "",
        ]
    )
    _append_section(
        lines,
        "源码文件：",
        [
            *(f"[新增] {path}" for path in report.sources.added),
            *(f"[删除] {path}" for path in report.sources.removed),
            *(f"[变化] {path}" for path in report.sources.changed),
        ],
    )
    lines.append("")
    _append_section(
        lines,
        "本地化键：",
        [
            *(f"[新增键] {item.label}" for item in report.localization.added),
            *(f"[删除键] {item.label}" for item in report.localization.removed),
            *(f"[值变化] {item.label}" for item in report.localization.changed),
        ],
    )
    lines.append("")
    _append_section(
        lines,
        "资源路径：",
        [
            *(f"[新增] {path}" for path in report.resources.added),
            *(f"[删除] {path}" for path in report.resources.removed),
            *(
                f"[大小变化] {item.path}（{item.old_bytes} → {item.new_bytes} 字节）"
                for item in report.resources.changed
            ),
        ],
    )
    lines.append("")
    _append_section(lines, "读取或解析错误：", errors)
    lines.append("")
    lines.extend(
        [
            "说明：本地化键按“语言/表文件 :: 键路径”表示；嵌套对象用点连接键路径。",
            "下一步：按目标 mod 用到的类型名、本地化键和资源路径筛选相关项，再阅读对应源码。",
        ]
    )
    if report.mod_filter is not None:
        lines.append(
            "筛选说明：--mod-root 仅基于静态文本、标识符和 res:// 路径匹配，"
            "无法涵盖反射、动态拼接字符串或基类间接继承造成的影响；"
            "需要排查隐藏影响时请不带 --mod-root 查看全量差异。"
        )
    return "\n".join(lines) + "\n"


def write_diff_report(report: DiffReport, output_path: str | Path) -> Path:
    """只创建一个新的报告文件；不覆盖已有文件，不写入快照目录。"""

    target = Path(output_path).expanduser()
    if not target.is_absolute():
        target = Path.cwd() / target
    target = target.resolve()
    if target.exists():
        raise ReportOutputError(f"输出目标已存在，工具不会覆盖：{target}")
    if not target.parent.is_dir():
        raise ReportOutputError(f"输出目标的父目录不存在：{target.parent}")
    try:
        target.relative_to(report.snapshot_root)
    except ValueError:
        pass
    else:
        raise ReportOutputError(
            f"报告不得写入参考快照根目录或其子目录：{report.snapshot_root}"
        )
    text = render_diff(report)
    try:
        with target.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(text)
    except FileExistsError as exc:
        raise ReportOutputError(f"输出目标已存在，工具不会覆盖：{target}") from exc
    except OSError as exc:
        raise ReportOutputError(f"报告写入失败：{target}（{exc}）") from exc
    return target


def format_diff_summary(report: DiffReport, output: Path) -> str:
    """指定输出文件后，标准输出只显示计数摘要。"""

    lines = [
        "版本差异报告已写入。",
        f"旧版本：{report.from_version}",
        f"新版本：{report.to_version}",
    ]
    if report.mod_filter is not None:
        lines.append(
            f"筛选目标：{report.mod_filter.mod_root}"
            f"（扫描 {report.mod_filter.scanned_files} 个文件）"
        )
    lines.extend(
        [
            *(f"{line}" for line in _counts_lines(report)),
            f"读取或解析错误：{len(report.errors)} 个",
            f"完整报告：{output}",
        ]
    )
    return "\n".join(lines)
