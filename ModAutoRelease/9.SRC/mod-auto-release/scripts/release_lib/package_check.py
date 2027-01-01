"""发布包 zip 的核对与打包。"""

from __future__ import annotations

import hashlib
import io
import os
import re
import stat
import tempfile
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

from .errors import PackageUsageError

IGNORED_TOP_DIR = ".sts2-workshop-uploader"
IGNORED_DEBUG_SUFFIX = ".pdb"


@dataclass
class PackageCheckResult:
    passed: bool
    expected_top: str
    expected_files: int = 0
    zip_files: int = 0
    issues: list[str] = field(default_factory=list)
    missing: list[str] = field(default_factory=list)
    extra: list[str] = field(default_factory=list)
    mismatched: list[str] = field(default_factory=list)
    debug_files: list[str] = field(default_factory=list)


@dataclass
class PackageBuildResult:
    output_path: Path
    top_name: str
    file_count: int
    size: int
    sha256: str
    excluded_pdb: int = 0


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _collect_installed_files(
    installed_mod_value: str | Path,
) -> tuple[Path, dict[str, Path], list[str]]:
    """返回安装目录、运行文件映射和应排除的调试符号列表。"""
    installed_mod = Path(installed_mod_value)
    if not installed_mod.exists():
        raise PackageUsageError(f"已安装 mod 目录不存在：{installed_mod}")
    if not installed_mod.is_dir():
        raise PackageUsageError(f"已安装 mod 路径不是目录：{installed_mod}")
    installed_mod = installed_mod.resolve()
    files: dict[str, Path] = {}
    debug_files: list[str] = []
    try:
        paths = sorted(installed_mod.rglob("*"))
    except OSError as exc:
        raise PackageUsageError(f"无法读取已安装 mod 目录：{installed_mod}（{exc}）") from exc
    for path in paths:
        if not path.is_file():
            continue
        relative = path.relative_to(installed_mod).as_posix()
        if relative == IGNORED_TOP_DIR or relative.startswith(IGNORED_TOP_DIR + "/"):
            continue
        if relative.lower().endswith(IGNORED_DEBUG_SUFFIX):
            debug_files.append(relative)
            continue
        files[relative] = path
    if not files:
        raise PackageUsageError(f"已安装 mod 目录中没有可核对的运行文件：{installed_mod}")
    return installed_mod, files, sorted(debug_files)


def collect_runtime_files(installed_mod_value: str | Path) -> dict[str, Path]:
    """返回已安装 mod 的运行文件映射，排除顶层上传器目录和 .pdb 调试符号。"""
    _, files, _ = _collect_installed_files(installed_mod_value)
    return files


def _invalid_segment(segments: list[str]) -> str | None:
    for segment in segments:
        if segment in ("", ".", ".."):
            return segment
    return None


def check_zip_data(
    data: bytes,
    installed_mod_value: str | Path,
    expected_top: str | None = None,
) -> PackageCheckResult:
    """核对 zip 字节是否是可安装且与已安装副本一致的发布包。"""
    installed_mod = Path(installed_mod_value)
    if not installed_mod.is_dir():
        raise PackageUsageError(f"已安装 mod 目录不存在：{installed_mod}")
    installed_mod = installed_mod.resolve()
    installed_files = collect_runtime_files(installed_mod)
    expected_top = expected_top or installed_mod.name
    issues: list[str] = []
    result = PackageCheckResult(
        passed=False,
        expected_top=expected_top,
        expected_files=len(installed_files),
    )
    try:
        archive = zipfile.ZipFile(io.BytesIO(data))
    except (zipfile.BadZipFile, zipfile.LargeZipFile, OSError) as exc:
        result.issues = [f"不是有效的 zip 压缩包：{exc}"]
        return result

    actual_files: dict[str, tuple[int, str]] = {}
    seen_names: set[str] = set()
    source_hashes: dict[str, tuple[int, str]] = {}
    for relative, path in installed_files.items():
        try:
            content = path.read_bytes()
        except OSError as exc:
            raise PackageUsageError(f"无法读取已安装文件：{path}（{exc}）") from exc
        source_hashes[relative] = (len(content), _sha256(content))

    with archive:
        if not archive.infolist():
            result.issues = ["压缩包为空"]
            return result
        for info in archive.infolist():
            name = info.filename
            original_name = getattr(info, "orig_filename", name)
            if not name:
                issues.append("压缩包含有空的条目名")
                continue
            if "\\" in original_name:
                issues.append(f"压缩包条目使用反斜杠：{original_name}")
                continue
            if name.startswith("/") or re.match(r"^[A-Za-z]:", name):
                issues.append(f"压缩包条目是绝对路径：{name}")
                continue
            if "\x00" in name:
                issues.append(f"压缩包条目包含空字符：{name!r}")
                continue
            is_dir = name.endswith("/")
            normalized = name.rstrip("/") if is_dir else name
            if not normalized:
                issues.append(f"压缩包条目路径为空：{name!r}")
                continue
            segments = normalized.split("/")
            bad_segment = _invalid_segment(segments)
            if bad_segment is not None:
                issues.append(f"压缩包路径包含非法段「{bad_segment}」：{name}")
                continue
            if normalized in seen_names:
                issues.append(f"压缩包含有重复条目：{name}")
                continue
            seen_names.add(normalized)
            if segments[0] != expected_top:
                issues.append(
                    f"条目不在预期顶层目录 {expected_top}/ 下：{name}"
                )
                continue
            if is_dir:
                continue
            if len(segments) < 2:
                issues.append(f"压缩包条目缺少文件名：{name}")
                continue
            mode = info.external_attr >> 16
            if stat.S_ISLNK(mode):
                issues.append(f"压缩包条目为符号链接：{name}")
                continue
            if info.flag_bits & 0x1:
                issues.append(f"压缩包条目已加密：{name}")
                continue
            relative = "/".join(segments[1:])
            if relative.lower().endswith(IGNORED_DEBUG_SUFFIX):
                result.debug_files.append(relative)
            try:
                content = archive.read(info)
            except (RuntimeError, zipfile.BadZipFile, NotImplementedError, OSError) as exc:
                issues.append(f"无法读取压缩包条目 {name}：{exc}")
                continue
            actual_files[relative] = (len(content), _sha256(content))

    expected_names = set(source_hashes)
    actual_names = set(actual_files)
    missing = sorted(expected_names - actual_names)
    extra = sorted(actual_names - expected_names)
    mismatched = sorted(
        name
        for name in expected_names & actual_names
        if source_hashes[name] != actual_files[name]
    )
    for name in missing:
        issues.append(f"缺少文件：{name}")
    for name in extra:
        issues.append(f"多余文件：{name}")
    for name in mismatched:
        issues.append(f"内容不一致：{name}")

    result.zip_files = len(actual_files)
    result.issues = issues
    result.missing = missing
    result.extra = extra
    result.mismatched = mismatched
    result.passed = not issues
    return result


def check_zip_file(zip_path_value: str | Path, installed_mod_value: str | Path) -> PackageCheckResult:
    zip_path = Path(zip_path_value)
    if not zip_path.exists():
        raise PackageUsageError(f"本地压缩包不存在：{zip_path}")
    if not zip_path.is_file():
        raise PackageUsageError(f"本地压缩包路径不是文件：{zip_path}")
    try:
        data = zip_path.read_bytes()
    except OSError as exc:
        raise PackageUsageError(f"无法读取本地压缩包：{zip_path}（{exc}）") from exc
    result = check_zip_data(data, installed_mod_value)
    result.expected_top = result.expected_top or zip_path.stem
    return result


def create_package(installed_mod_value: str | Path, output_path_value: str | Path) -> PackageBuildResult:
    """从已安装 mod 目录生成正确布局的 zip；不覆盖已有文件。"""
    installed_mod, installed_files, debug_files = _collect_installed_files(installed_mod_value)
    top_name = installed_mod.name
    output_path = Path(output_path_value).expanduser().resolve()
    if output_path.exists():
        raise PackageUsageError(f"输出文件已存在，拒绝覆盖：{output_path}")
    parent = output_path.parent
    try:
        parent.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise PackageUsageError(f"无法创建输出目录：{parent}（{exc}）") from exc

    temp_fd, temp_name = tempfile.mkstemp(
        prefix=f".{output_path.name}.",
        suffix=".tmp",
        dir=parent,
    )
    os.close(temp_fd)
    temp_path = Path(temp_name)
    try:
        with zipfile.ZipFile(temp_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
            for relative in sorted(installed_files):
                archive.write(installed_files[relative], arcname=f"{top_name}/{relative}")
        data = temp_path.read_bytes()
        validation = check_zip_data(data, installed_mod, expected_top=top_name)
        if not validation.passed:
            raise PackageUsageError(
                "生成后的压缩包未通过自检：" + "；".join(validation.issues)
            )
        if output_path.exists():
            raise PackageUsageError(f"输出文件已存在，拒绝覆盖：{output_path}")
        os.replace(temp_path, output_path)
    except Exception:
        try:
            if temp_path.exists():
                temp_path.unlink()
        except OSError:
            pass
        raise
    data = output_path.read_bytes()
    return PackageBuildResult(
        output_path=output_path,
        top_name=top_name,
        file_count=len(installed_files),
        size=len(data),
        sha256=_sha256(data),
        excluded_pdb=len(debug_files),
    )


def render_result(result: PackageCheckResult, header_lines: list[str] | None = None) -> str:
    lines = list(header_lines or [])
    lines.append(f"期望顶层目录：{result.expected_top}/")
    lines.append(f"期望运行文件：{result.expected_files} 个；压缩包内文件：{result.zip_files} 个")
    if result.debug_files:
        lines.append(
            "压缩包包含 .pdb 调试符号（不得发布）：" + "、".join(result.debug_files)
        )
    if result.passed:
        lines.append("结果：通过。压缩包布局正确，文件集合与内容均与已安装 mod 的副本逐字节一致。")
    else:
        lines.append("结果：失败")
        lines.append("问题：")
        lines.extend(f"- {issue}" for issue in result.issues)
    return "\n".join(lines)
