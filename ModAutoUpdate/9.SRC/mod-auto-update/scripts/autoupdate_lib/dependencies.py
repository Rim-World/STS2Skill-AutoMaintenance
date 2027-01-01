"""汇总 STS2 mod 的清单声明、工程引用、本机安装与上游版本。"""

from __future__ import annotations

import json
import os
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Callable

from .config import Config
from .github import REPO_RE, UpstreamInfo, query_latest
from .versions import SemVer, parse_semver


REGISTRY_PATH = Path(__file__).with_name("dependencies.json")
IGNORED_DIR_NAMES = {
    "bin",
    "obj",
    ".git",
    ".godot",
    ".vs",
    "node_modules",
    "packages",
    "localization",
    "tmp",
    "__pycache__",
}
BUILTIN_ASSEMBLY_NAMES = {"sts2", "0harmony", "godotsharp", "steamworks.net"}
STATUS_LABELS = {
    "current": "已是最新",
    "update_available": "有可用更新",
    "blocked": "本机版本不满足最低版本",
    "unknown": "无法完整判断",
}


class DependencyBlockedError(Exception):
    """目标目录不具备开始依赖检查的条件。"""


@dataclass(frozen=True)
class RegistryEntry:
    github_repo: str
    package_prefixes: tuple[str, ...]
    dll_prefixes: tuple[str, ...]


@dataclass(frozen=True)
class ManifestRecord:
    path: Path
    mod_id: str
    mod_version: str


@dataclass(frozen=True)
class DeclaredMinimum:
    value: str
    manifest: Path
    parsed: SemVer | None = None


@dataclass(frozen=True)
class CompileReference:
    project: str
    kind: str
    name: str
    version: str | None = None
    hint_path: str | None = None
    expanded_hint_path: str | None = None
    compat_target: str | None = None


@dataclass(frozen=True)
class LocalInstallation:
    value: str
    manifest_path: Path
    install_dir: Path
    parsed: SemVer | None = None


@dataclass
class DependencyRecord:
    id: str
    github_repo: str | None
    declared_minima: list[DeclaredMinimum] = field(default_factory=list)
    compile_refs: list[CompileReference] = field(default_factory=list)
    local_installations: list[LocalInstallation] = field(default_factory=list)
    upstream: UpstreamInfo | None = None
    status: str = "unknown"
    issues: list[str] = field(default_factory=list)
    outdated_compile_refs: list[str] = field(default_factory=list)
    outdated_declared_minima: list[str] = field(default_factory=list)


@dataclass
class DependencyReport:
    root: Path
    manifests: list[ManifestRecord]
    projects: list[str]
    dependencies: list[DependencyRecord]
    notes: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    @property
    def exit_code(self) -> int:
        if self.errors:
            return 4
        if any(
            item.status not in ("current", "update_available")
            for item in self.dependencies
        ):
            return 4
        return 0


def load_registry(path: Path = REGISTRY_PATH) -> dict[str, RegistryEntry]:
    """读取随技能提供的依赖仓库登记表，格式错误视为工具内部错误。"""

    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"依赖登记表不可读：{path}（{exc}）") from exc
    if not isinstance(data, dict) or data.get("schema_version") != 1:
        raise RuntimeError(f"依赖登记表的 schema_version 不是 1：{path}")
    raw_entries = data.get("dependencies")
    if not isinstance(raw_entries, dict):
        raise RuntimeError(f"依赖登记表缺少 dependencies 对象：{path}")
    entries: dict[str, RegistryEntry] = {}
    for dep_id, raw in raw_entries.items():
        if not isinstance(dep_id, str) or not dep_id.strip() or not isinstance(raw, dict):
            raise RuntimeError(f"依赖登记表含有无效的依赖项：{path}")
        repo = raw.get("github_repo")
        packages = raw.get("package_prefixes")
        dlls = raw.get("dll_prefixes")
        if not isinstance(repo, str) or not REPO_RE.fullmatch(repo):
            raise RuntimeError(f"依赖 {dep_id} 的 github_repo 无效：{path}")
        if (
            not isinstance(packages, list)
            or not packages
            or not all(isinstance(item, str) and item.strip() for item in packages)
        ):
            raise RuntimeError(f"依赖 {dep_id} 的 package_prefixes 无效：{path}")
        if (
            not isinstance(dlls, list)
            or not dlls
            or not all(isinstance(item, str) and item.strip() for item in dlls)
        ):
            raise RuntimeError(f"依赖 {dep_id} 的 dll_prefixes 无效：{path}")
        entries[dep_id.strip()] = RegistryEntry(
            github_repo=repo,
            package_prefixes=tuple(item.strip() for item in packages),
            dll_prefixes=tuple(item.strip() for item in dlls),
        )
    return entries


def _local_name(tag: object) -> str:
    text = str(tag)
    return text.rsplit("}", 1)[-1]


def _manifest_file_candidate(path: Path) -> bool:
    name = path.name.lower()
    if name in ("mod_manifest.json", "manifest.json"):
        return True
    return path.stem.lower() == path.parent.name.lower()


def _iter_json_files(base: Path, max_depth: int):
    for directory, dirnames, filenames in os.walk(base, topdown=True, followlinks=False):
        current = Path(directory)
        try:
            depth = len(current.relative_to(base).parts)
        except ValueError:
            depth = max_depth
        dirnames[:] = sorted(
            name
            for name in dirnames
            if name.lower() not in IGNORED_DIR_NAMES and depth < max_depth
        )
        for name in sorted(filenames):
            path = current / name
            if path.suffix.lower() == ".json":
                yield path


def _is_mod_manifest(data: object) -> bool:
    if not isinstance(data, dict):
        return False
    mod_id = data.get("id")
    version = data.get("version")
    if not isinstance(mod_id, str) or not mod_id.strip():
        return False
    if not isinstance(version, str) or not version.strip():
        return False
    return any(
        key in data
        for key in ("dependencies", "min_game_version", "has_dll", "has_pck", "affects_gameplay")
    )


def _scan_manifests(
    base: Path, *, max_depth: int, record_errors: bool
) -> tuple[list[tuple[ManifestRecord, dict]], list[str]]:
    found: list[tuple[ManifestRecord, dict]] = []
    errors: list[str] = []
    for path in _iter_json_files(base, max_depth):
        try:
            if path.stat().st_size > 2_000_000:
                continue
        except OSError:
            continue
        try:
            raw = json.loads(path.read_text(encoding="utf-8-sig"))
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            if record_errors and _manifest_file_candidate(path):
                errors.append(f"清单文件无法解析：{path}（{type(exc).__name__}: {exc}）")
            continue
        if not _is_mod_manifest(raw):
            continue
        assert isinstance(raw, dict)
        record = ManifestRecord(
            path=path.resolve(),
            mod_id=str(raw["id"]).strip(),
            mod_version=str(raw["version"]).strip(),
        )
        found.append((record, raw))
    found.sort(key=lambda pair: pair[0].path.as_posix())
    return found, errors


def _iter_project_files(base: Path):
    for directory, dirnames, filenames in os.walk(base, topdown=True, followlinks=False):
        dirnames[:] = sorted(
            name for name in dirnames if name.lower() not in IGNORED_DIR_NAMES
        )
        current = Path(directory)
        for name in sorted(filenames):
            if name.lower().endswith(".csproj"):
                yield current / name


def _properties(root: ET.Element) -> tuple[dict[str, str], list[str]]:
    """解析工程属性：无条件属性按后定义覆盖前定义，并记录带 Condition 的属性名。"""

    unconditional: dict[str, str] = {}
    conditional_fallback: dict[str, str] = {}
    conditional_names: set[str] = set()
    for group in list(root):
        if _local_name(group.tag) != "PropertyGroup":
            continue
        group_has_condition = bool((group.get("Condition") or "").strip())
        for child in list(group):
            if len(child) != 0 or child.text is None:
                continue
            value = child.text.strip()
            if not value:
                continue
            raw_name = _local_name(child.tag)
            key = raw_name.lower()
            child_has_condition = bool((child.get("Condition") or "").strip())
            if group_has_condition or child_has_condition:
                conditional_names.add(raw_name)
                conditional_fallback[key] = value
            else:
                unconditional[key] = value
    merged = dict(conditional_fallback)
    merged.update(unconditional)
    return merged, sorted(conditional_names)


def _find_directory_build_props(project_path: Path, stop_root: Path) -> list[Path]:
    found: list[Path] = []
    current = project_path.parent.resolve()
    boundary = stop_root.resolve()
    while True:
        try:
            for item in current.iterdir():
                if item.is_file() and item.name.lower() == "directory.build.props":
                    found.append(item.resolve())
        except OSError:
            pass
        if current == boundary or current.parent == current:
            break
        try:
            current.relative_to(boundary)
        except ValueError:
            break
        current = current.parent
    return found


def _expand_properties(value: str, properties: dict[str, str]) -> str:
    pattern = re.compile(r"\$\(([^()]+)\)")
    text = value
    for _ in range(8):
        changed = False

        def replace(match: re.Match[str]) -> str:
            nonlocal changed
            replacement = properties.get(match.group(1).strip().lower())
            if replacement is None:
                return match.group(0)
            changed = True
            return replacement

        updated = pattern.sub(replace, text)
        if not changed or updated == text:
            break
        text = updated
    return text


def _match_prefix(name: str, prefix: str) -> bool:
    return name == prefix or name.startswith(prefix + ".") or name.startswith(prefix + "-")


def _package_prefix_index(registry: dict[str, RegistryEntry]) -> list[tuple[str, str]]:
    pairs = [
        (prefix.lower(), dep_id)
        for dep_id, entry in registry.items()
        for prefix in entry.package_prefixes
    ]
    return sorted(pairs, key=lambda pair: len(pair[0]), reverse=True)


def _dll_prefix_index(registry: dict[str, RegistryEntry]) -> list[tuple[str, str]]:
    pairs = [
        (prefix.lower(), dep_id)
        for dep_id, entry in registry.items()
        for prefix in entry.dll_prefixes
    ]
    return sorted(pairs, key=lambda pair: len(pair[0]), reverse=True)


def _match_index(
    candidates: list[str], index: list[tuple[str, str]]
) -> str | None:
    for candidate in candidates:
        lowered = candidate.lower()
        for prefix, dep_id in index:
            if _match_prefix(lowered, prefix):
                return dep_id
    return None


def _child_text(element: ET.Element, name: str) -> str | None:
    for child in list(element):
        if _local_name(child.tag).lower() == name.lower():
            if child.text and child.text.strip():
                return child.text.strip()
    return None


def _compat_target(expanded_hint: str) -> str | None:
    normalized = expanded_hint.replace("\\", "/")
    match = re.search(r"(?:^|/)compat/([^/]+)/", normalized, flags=re.IGNORECASE)
    return match.group(1) if match else None


def _read_compile_refs(
    projects: list[Path],
    target_root: Path,
    registry: dict[str, RegistryEntry],
    errors: list[str],
    notes: list[str],
    ignored_packages: set[str],
    ignored_assemblies: set[str],
) -> dict[str, list[CompileReference]]:
    package_index = _package_prefix_index(registry)
    dll_index = _dll_prefix_index(registry)
    refs: dict[str, list[CompileReference]] = {}
    seen_props: set[Path] = set()
    for project_path in projects:
        relative = project_path.relative_to(target_root).as_posix()
        for props_path in _find_directory_build_props(project_path, target_root):
            if props_path not in seen_props:
                seen_props.add(props_path)
                props_rel = props_path.relative_to(target_root).as_posix()
                notes.append(
                    f"检测到 {props_rel}，工具未解析 Directory.Build.props 中的共享属性，请核对是否影响引用。"
                )
        try:
            tree = ET.parse(project_path)
        except (ET.ParseError, OSError) as exc:
            errors.append(f"工程文件无法解析：{relative}（{type(exc).__name__}: {exc}）")
            continue
        root = tree.getroot()
        properties, conditional_names = _properties(root)
        if conditional_names:
            notes.append(
                f"工程 {relative} 含有带 Condition 的属性（{', '.join(conditional_names)}），"
                "工具未求值条件分支，请直接核对原始 .csproj。"
            )
        for element in root.iter():
            tag = _local_name(element.tag).lower()
            if tag == "packagereference":
                package = (
                    element.get("Include")
                    or element.get("Update")
                    or ""
                ).strip()
                if not package:
                    continue
                dep_id = _match_index([package], package_index)
                if dep_id is None:
                    ignored_packages.add(package)
                    continue
                version = element.get("Version") or _child_text(element, "Version")
                if version is not None:
                    version = version.strip() or None
                refs.setdefault(dep_id, []).append(
                    CompileReference(
                        project=relative, kind="package", name=package, version=version
                    )
                )
            elif tag == "reference":
                include = (element.get("Include") or element.get("Update") or "").strip()
                if not include:
                    continue
                hint = element.get("HintPath") or _child_text(element, "HintPath")
                hint = hint.strip() if hint else None
                expanded = _expand_properties(hint, properties).replace("\\", "/") if hint else ""
                candidates = [include]
                if expanded:
                    candidates.append(expanded.rsplit("/", 1)[-1])
                for candidate in list(candidates):
                    if candidate.lower().endswith(".dll"):
                        candidates.append(candidate[:-4])
                dep_id = _match_index(candidates, dll_index)
                simple_name = include.lower()
                if simple_name.endswith(".dll"):
                    simple_name = simple_name[:-4]
                if dep_id is None:
                    if simple_name and simple_name not in BUILTIN_ASSEMBLY_NAMES:
                        ignored_assemblies.add(include)
                    continue
                refs.setdefault(dep_id, []).append(
                    CompileReference(
                        project=relative,
                        kind="assembly",
                        name=include,
                        hint_path=hint,
                        expanded_hint_path=expanded or None,
                        compat_target=_compat_target(expanded) if expanded else None,
                    )
                )
    return refs


def _scan_installed(
    config: Config,
    wanted_ids: set[str],
    notes: list[str],
) -> dict[str, list[LocalInstallation]]:
    found: dict[str, list[LocalInstallation]] = {dep_id: [] for dep_id in wanted_ids}
    for base in config.installed_mod_dirs:
        if not base.is_dir():
            notes.append(f"跳过本机安装目录（不存在）：{base}")
            continue
        try:
            packages = sorted((item for item in base.iterdir() if item.is_dir()), key=lambda item: item.name)
        except OSError as exc:
            notes.append(f"跳过本机安装目录（无法读取）：{base}（{exc}）")
            continue
        for package in packages:
            manifests, _ = _scan_manifests(package, max_depth=2, record_errors=False)
            for record, _raw in manifests:
                if record.mod_id not in wanted_ids:
                    continue
                parsed = parse_semver(record.mod_version)
                found[record.mod_id].append(
                    LocalInstallation(
                        value=record.mod_version,
                        manifest_path=record.path,
                        install_dir=package.resolve(),
                        parsed=parsed,
                    )
                )
    for items in found.values():
        items.sort(key=lambda item: (item.install_dir.as_posix(), item.manifest_path.as_posix()))
    return found


@dataclass
class _Facts:
    id: str
    github_repo: str | None
    declared_minima: list[DeclaredMinimum] = field(default_factory=list)
    compile_refs: list[CompileReference] = field(default_factory=list)
    local_installations: list[LocalInstallation] = field(default_factory=list)
    upstream: UpstreamInfo | None = None
    issues: list[str] = field(default_factory=list)


def _manifest_dependency_facts(
    manifests: list[tuple[ManifestRecord, dict]],
    registry: dict[str, RegistryEntry],
    errors: list[str],
) -> dict[str, _Facts]:
    facts: dict[str, _Facts] = {}

    def ensure(dep_id: str) -> _Facts:
        if dep_id not in facts:
            entry = registry.get(dep_id)
            facts[dep_id] = _Facts(
                id=dep_id,
                github_repo=entry.github_repo if entry is not None else None,
            )
        return facts[dep_id]

    for record, raw in manifests:
        entries = raw.get("dependencies", [])
        if entries is None:
            continue
        if not isinstance(entries, list):
            errors.append(
                f"清单 {record.path} 的 dependencies 不是数组，已忽略该字段。"
            )
            continue
        for index, entry in enumerate(entries):
            if not isinstance(entry, dict):
                errors.append(
                    f"清单 {record.path} 的 dependencies[{index}] 不是对象。"
                )
                continue
            raw_id = entry.get("id")
            if not isinstance(raw_id, str) or not raw_id.strip():
                errors.append(
                    f"清单 {record.path} 的 dependencies[{index}] 缺少非空 id。"
                )
                continue
            dep_id = raw_id.strip()
            fact = ensure(dep_id)
            if "min_version" not in entry or entry.get("min_version") is None:
                continue
            raw_minimum = entry.get("min_version")
            if not isinstance(raw_minimum, str) or not raw_minimum.strip():
                fact.issues.append(
                    f"清单 {record.path} 的 {dep_id}.min_version 不是非空字符串："
                    f"{raw_minimum!r}"
                )
                continue
            value = raw_minimum.strip()
            parsed = parse_semver(value)
            fact.declared_minima.append(
                DeclaredMinimum(value=value, manifest=record.path, parsed=parsed)
            )
            if parsed is None:
                fact.issues.append(
                    f"清单声明的最低版本无法解析：{dep_id} {value}（{record.path}）"
                )
    return facts


def _query_upstream_safely(
    dep_id: str,
    github_repo: str | None,
    upstream_lookup: Callable[[str], UpstreamInfo],
) -> tuple[UpstreamInfo | None, list[str]]:
    issues: list[str] = []
    if github_repo is None:
        return None, [f"依赖 {dep_id} 未登记 GitHub 仓库；没有查询上游版本。"]
    try:
        upstream = upstream_lookup(github_repo)
    except (OSError, ValueError, TypeError, RuntimeError, LookupError) as exc:
        # 单个查询的已知运行异常隔离为 unknown。
        queried_at = datetime.now().astimezone().isoformat(timespec="seconds")
        upstream = UpstreamInfo(
            status="unknown",
            version=None,
            source_kind=None,
            source_url=None,
            queried_at=queried_at,
            error=f"查询异常：{type(exc).__name__}: {exc}",
        )
    if not isinstance(upstream, UpstreamInfo):
        queried_at = datetime.now().astimezone().isoformat(timespec="seconds")
        upstream = UpstreamInfo(
            status="unknown",
            version=None,
            source_kind=None,
            source_url=None,
            queried_at=queried_at,
            error=f"上游查询返回了意外类型：{type(upstream).__name__}",
        )
    if upstream.status != "ok" or not isinstance(upstream.version, str):
        issues.append(f"上游版本未知：{upstream.error or '没有返回可用版本'}")
        return upstream, issues
    if parse_semver(upstream.version) is None:
        issues.append(f"上游版本无法解析：{upstream.version}")
        upstream = UpstreamInfo(
            status="unknown",
            version=upstream.version,
            source_kind=upstream.source_kind,
            source_url=upstream.source_url,
            queried_at=upstream.queried_at,
            error=f"上游版本无法解析：{upstream.version}",
        )
    return upstream, issues


def _finish_fact(
    fact: _Facts,
    local_installations: list[LocalInstallation],
    upstream_lookup: Callable[[str], UpstreamInfo],
) -> DependencyRecord:
    fact.local_installations = local_installations
    upstream, upstream_issues = _query_upstream_safely(
        fact.id, fact.github_repo, upstream_lookup
    )
    fact.upstream = upstream
    fact.issues.extend(upstream_issues)

    declared_valid = [item for item in fact.declared_minima if item.parsed is not None]
    declared_invalid = any(item.parsed is None for item in fact.declared_minima)
    local_invalid = any(item.parsed is None for item in local_installations)
    for item in local_installations:
        if item.parsed is None:
            fact.issues.append(
                f"本机安装版本无法解析：{item.value}（{item.manifest_path}）"
            )

    below_minimum: list[LocalInstallation] = []
    for item in local_installations:
        if item.parsed is None:
            continue
        violated = [declared for declared in declared_valid if item.parsed < declared.parsed]
        if violated:
            below_minimum.append(item)
            highest = max(violated, key=lambda entry: entry.parsed)
            fact.issues.append(
                f"本机安装 {item.value} 低于清单最低版本 {highest.value}"
                f"（{item.manifest_path}；对应声明 {highest.manifest}）。"
            )

    upstream_parsed = (
        parse_semver(upstream.version)
        if upstream is not None
        and upstream.status == "ok"
        and isinstance(upstream.version, str)
        else None
    )
    if below_minimum:
        status = "blocked"
    elif declared_invalid or local_invalid:
        status = "unknown"
    elif upstream is None or upstream_parsed is None:
        status = "unknown"
    elif not local_installations:
        status = "unknown"
        fact.issues.append("配置的本机安装目录中没有找到该依赖，无法和上游比较。")
    else:
        highest_local = max(
            (item.parsed for item in local_installations if item.parsed is not None)
        )
        status = "update_available" if highest_local < upstream_parsed else "current"

    outdated_compile_refs: list[str] = []
    outdated_declared_minima: list[str] = []
    if upstream_parsed is not None and upstream is not None and upstream.version:
        for ref in fact.compile_refs:
            if ref.kind != "package" or not ref.version:
                continue
            pkg_parsed = parse_semver(ref.version)
            if pkg_parsed is not None and pkg_parsed < upstream_parsed:
                detail = f"{ref.name} {ref.version} < 上游 {upstream.version}（{ref.project}）"
                outdated_compile_refs.append(detail)
                fact.issues.append(f"工程包引用落后于上游：{detail}。")
        for declared in declared_valid:
            if declared.parsed is not None and declared.parsed < upstream_parsed:
                outdated_declared_minima.append(
                    f"min_version {declared.value} < 上游 {upstream.version}（{declared.manifest}）"
                )

    fact.declared_minima.sort(key=lambda item: (item.value, item.manifest.as_posix()))
    fact.compile_refs.sort(
        key=lambda item: (
            item.project,
            item.kind,
            item.name,
            item.hint_path or "",
        )
    )
    unique_issues = list(dict.fromkeys(fact.issues))
    return DependencyRecord(
        id=fact.id,
        github_repo=fact.github_repo,
        declared_minima=fact.declared_minima,
        compile_refs=fact.compile_refs,
        local_installations=local_installations,
        upstream=upstream,
        status=status,
        issues=unique_issues,
        outdated_compile_refs=outdated_compile_refs,
        outdated_declared_minima=outdated_declared_minima,
    )


def check_dependencies(
    root: str | Path,
    config: Config,
    upstream_lookup: Callable[[str], UpstreamInfo] = query_latest,
) -> DependencyReport:
    """只读汇总一个目标 mod 的依赖事实，返回可渲染的报告。"""

    target_root = Path(root).expanduser().resolve()
    if not target_root.exists():
        raise DependencyBlockedError(f"目标目录不存在：{target_root}")
    if not target_root.is_dir():
        raise DependencyBlockedError(f"目标路径不是目录：{target_root}")

    source_base = target_root / "9.SRC"
    if not source_base.is_dir():
        source_base = target_root

    scanned, scan_errors = _scan_manifests(
        source_base, max_depth=4, record_errors=True
    )
    if not scanned:
        detail = f"扫描目录：{source_base}"
        if scan_errors:
            detail += "\n" + "\n".join(f"  - {item}" for item in scan_errors)
        raise DependencyBlockedError(
            "没有找到可识别的 mod 清单。请确认目标目录包含 9.SRC 或就是 mod 仓库根目录。\n"
            f"{detail}"
        )

    registry = load_registry()
    errors = list(scan_errors)
    notes: list[str] = []
    facts = _manifest_dependency_facts(scanned, registry, errors)

    project_files = sorted(
        _iter_project_files(source_base),
        key=lambda path: path.relative_to(target_root).as_posix(),
    )
    projects = [path.relative_to(target_root).as_posix() for path in project_files]
    ignored_packages: set[str] = set()
    ignored_assemblies: set[str] = set()
    compile_refs = _read_compile_refs(
        project_files,
        target_root,
        registry,
        errors,
        notes,
        ignored_packages,
        ignored_assemblies,
    )
    for dep_id, refs in compile_refs.items():
        if dep_id not in facts:
            entry = registry.get(dep_id)
            facts[dep_id] = _Facts(
                id=dep_id,
                github_repo=entry.github_repo if entry is not None else None,
            )
        facts[dep_id].compile_refs.extend(refs)

    if ignored_packages:
        notes.append(
            "已忽略未登记为 STS2 基础 mod 的包引用：" + "、".join(sorted(ignored_packages))
        )
    if ignored_assemblies:
        notes.append(
            "已忽略未登记为 STS2 基础 mod 的程序集引用："
            + "、".join(sorted(ignored_assemblies))
        )

    local_installations = _scan_installed(config, set(facts), notes)
    if not config.installed_mod_dirs:
        notes.append("配置没有设置 installed_mod_dirs，未检查本机安装版本。")

    dependencies = [
        _finish_fact(facts[dep_id], local_installations.get(dep_id, []), upstream_lookup)
        for dep_id in sorted(facts)
    ]
    manifests = [record for record, _raw in scanned]
    return DependencyReport(
        root=target_root,
        manifests=manifests,
        projects=projects,
        dependencies=dependencies,
        notes=notes,
        errors=errors,
    )


def _render_upstream(item: DependencyRecord) -> list[str]:
    upstream = item.upstream
    if upstream is None:
        return ["上游版本：未登记 GitHub 仓库，未查询。"]
    if upstream.status == "ok" and upstream.version:
        kind = "GitHub Release" if upstream.source_kind == "release" else "GitHub 标签"
        lines = [
            f"上游版本：{upstream.version}（{kind}）",
            f"  来源 URL：{upstream.source_url or '未记录'}",
            f"  查询时间：{upstream.queried_at}",
        ]
        if upstream.fallback_note:
            lines.append(f"  回退说明：{upstream.fallback_note}")
        return lines
    lines = ["上游版本：查询失败（unknown）", f"  查询时间：{upstream.queried_at}"]
    if upstream.error:
        lines.append(f"  失败原因：{upstream.error}")
    return lines


def _next_action(item: DependencyRecord) -> str:
    if item.status == "current":
        if item.outdated_compile_refs:
            return (
                "本机安装版本不低于上游，但存在落后于上游的工程包引用；"
                "先核对上游新版兼容性，再评估同步升级工程包版本与清单最低版本。"
            )
        return "本机已知版本满足声明且不低于上游版本。继续核对目标游戏版本的兼容性。"
    if item.status == "update_available":
        version = item.upstream.version if item.upstream is not None else "上游版本"
        return (
            f"先核对上游 {version} 是否适合目标游戏版本，再按目标仓库规则更新清单最低版本、"
            "工程引用和受影响代码并验证。本工具不自动修改文件。"
        )
    if item.status == "blocked":
        return "先用满足清单最低版本的本机安装替换较旧副本，或与用户确认调整声明后重查。"
    return "按失败或无法比较项补查；确认前不要把该依赖写成已是最新或已兼容。"


def render_dependency_report(report: DependencyReport) -> str:
    """把依赖事实渲染为完整中文报告。"""

    lines = [
        "依赖检查",
        f"目标：{report.root}",
        f"清单：{len(report.manifests)} 份",
    ]
    for record in report.manifests:
        lines.append(
            f"  - {record.mod_id} {record.mod_version}：{record.path}"
        )
    lines.append(f"工程：{len(report.projects)} 个")
    for project in report.projects:
        lines.append(f"  - {project}")
    if report.errors:
        lines.append(f"解析错误：{len(report.errors)} 个")
        lines.extend(f"  - {item}" for item in report.errors)

    if not report.dependencies:
        lines.extend(
            [
                "结论：未发现声明的第三方依赖或已登记的工程引用。",
                "下一步：无需检查依赖更新，继续处理目标版本适配。",
            ]
        )
    else:
        lines.extend(
            [
                f"依赖：{len(report.dependencies)} 个",
                "汇总："
                + "；".join(
                    f"{STATUS_LABELS[key]} {count}"
                    for key in ("current", "update_available", "blocked", "unknown")
                    for count in [
                        sum(1 for item in report.dependencies if item.status == key)
                    ]
                ),
            ]
        )
        for item in report.dependencies:
            lines.extend(["", f"## {item.id}"])
            lines.append(
                f"状态：{STATUS_LABELS.get(item.status, item.status)}（{item.status}）"
            )
            repo_url = (
                f"https://github.com/{item.github_repo}"
                if item.github_repo
                else "未登记"
            )
            lines.append(f"GitHub 仓库：{repo_url}")
            lines.append("清单声明：")
            if item.declared_minima:
                for declared in item.declared_minima:
                    lines.append(
                        f"  - 最低版本 {declared.value}（来源清单：{declared.manifest}）"
                    )
            else:
                lines.append("  - 没有声明最低版本")
            lines.append("工程引用：")
            if item.compile_refs:
                for ref in item.compile_refs:
                    if ref.kind == "package":
                        lines.append(
                            f"  - NuGet 包 {ref.name}，版本 {ref.version or '未显式指定'}"
                            f"（{ref.project}）"
                        )
                    else:
                        detail = f"HintPath {ref.hint_path or '未写'}"
                        if ref.compat_target:
                            detail += f"，编译兼容目标 {ref.compat_target}"
                        lines.append(
                            f"  - 程序集 {ref.name}，{detail}（{ref.project}）"
                        )
            else:
                lines.append("  - 没有找到匹配的工程引用")
            lines.append("本机安装：")
            if item.local_installations:
                for local in item.local_installations:
                    lines.append(
                        f"  - {local.value}（清单 {local.manifest_path}；"
                        f"安装目录 {local.install_dir}）"
                    )
            else:
                lines.append("  - 没有在配置的本机安装目录中找到")
            lines.extend(_render_upstream(item))
            if item.outdated_compile_refs:
                lines.append("工程引用对比：存在落后于上游的工程包引用")
                lines.extend(f"  - {entry}" for entry in item.outdated_compile_refs)
            elif (
                item.upstream is not None
                and item.upstream.status == "ok"
                and any(ref.kind == "package" and ref.version for ref in item.compile_refs)
            ):
                lines.append("工程引用对比：带版本的工程包引用均不低于上游")
            if item.outdated_declared_minima:
                lines.append("清单声明对比：最低版本低于上游（如非刻意保留向下兼容，请评估是否同步提高）")
                lines.extend(f"  - {entry}" for entry in item.outdated_declared_minima)
            if item.issues:
                lines.append("注意：")
                lines.extend(f"  - {issue}" for issue in item.issues)
            lines.append(f"下一步：{_next_action(item)}")

    if report.errors or any(
        item.status in ("blocked", "unknown") for item in report.dependencies
    ):
        lines.append("")
        lines.append("总体结论：检查未完全通过。请看上面的错误或未知项，不要把它们当成已是最新。")
    elif any(item.status == "update_available" for item in report.dependencies):
        lines.append("")
        lines.append("总体结论：检查完成，发现可用更新。是否兼容目标游戏版本仍需 Agent 核对。")
    elif any(item.outdated_compile_refs for item in report.dependencies):
        lines.append("")
        lines.append(
            "总体结论：本机安装没有落后于上游，但存在落后于上游的工程包引用（NuGet），请核对是否升级工程包版本。"
        )
    elif report.dependencies:
        lines.append("")
        lines.append("总体结论：检查完成，已知版本没有落后于上游。")

    if report.notes:
        lines.append("")
        lines.append("说明：")
        lines.extend(f"  - {note}" for note in report.notes)
    lines.extend(
        [
            "",
            "限制：本工具只汇总事实，不判断上游新版是否兼容目标游戏版本，也不修改清单、工程、源码、配置、游戏目录或参考库。",
        ]
    )
    return "\n".join(lines) + "\n"
