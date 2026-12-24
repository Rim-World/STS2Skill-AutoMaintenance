"""参考快照的完整度检查和从本机版本文件生成快照。"""

from __future__ import annotations

import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path, PurePosixPath
from typing import Callable

from . import __version__
from .config import Config
from .pck import PckError, extract_reference_files


COUNT_KEYS = (
    "pck_entries",
    "decompiled_cs",
    "localization_files",
    "localization_languages",
    "card_index_keys",
)
ILSPY_TIMEOUT_SECONDS = 900


class BlockedError(Exception):
    """前置条件不满足，没有开始需要写文件的步骤。"""


class GenerationError(Exception):
    """生成过程开始后失败；可能留下 staging 供诊断。"""


def normalize_version(raw: str) -> str:
    if not isinstance(raw, str):
        raise ValueError("版本号必须是字符串。")
    text = raw.strip()
    if text[:1] in ("v", "V"):
        text = text[1:]
    if not re.fullmatch(r"[0-9]+(?:\.[0-9]+){2,}(?:[-+][0-9A-Za-z.-]+)?", text):
        raise ValueError(f"版本号格式不合法：{raw!r}。应写成 0.115.0 或 v0.115.0。")
    return text


def _version_tuple(version: str) -> tuple[int, ...]:
    main = re.split(r"[-+]", version, maxsplit=1)[0]
    return tuple(int(part) for part in main.split("."))


def _xml_required(version: str) -> bool:
    return _version_tuple(version) >= (0, 115, 0)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _count_lines(path: Path) -> int:
    with path.open("r", encoding="utf-8", errors="replace") as stream:
        return sum(1 for line in stream if line.strip())


def scan_counts(directory: Path) -> dict[str, int]:
    counts = {key: 0 for key in COUNT_KEYS}
    filelist = directory / "filelist.txt"
    if filelist.is_file():
        counts["pck_entries"] = _count_lines(filelist)
    decompiled = directory / "decompiled"
    if decompiled.is_dir():
        counts["decompiled_cs"] = sum(
            1 for path in decompiled.rglob("*.cs") if path.is_file()
        )
    localization = directory / "localization"
    if localization.is_dir():
        counts["localization_files"] = sum(
            1 for path in localization.rglob("*") if path.is_file()
        )
        counts["localization_languages"] = sum(
            1
            for child in localization.iterdir()
            if child.is_dir() and any(path.is_file() for path in child.rglob("*"))
        )
    card_index = directory / "card-index-eng-zhs.json"
    if card_index.is_file():
        try:
            loaded = json.loads(card_index.read_text(encoding="utf-8-sig"))
            if isinstance(loaded, dict):
                counts["card_index_keys"] = len(loaded)
        except (OSError, json.JSONDecodeError):
            pass
    return counts


@dataclass
class SnapshotCheck:
    version: str
    path: Path
    status: str
    passed: list[str]
    issues: list[str]
    notes: list[str]
    counts: dict[str, int]


def _check_manifest(directory: Path, version: str, counts: dict[str, int]) -> tuple[list[str], list[str]]:
    passed: list[str] = []
    issues: list[str] = []
    manifest_path = directory / "snapshot.json"
    if not manifest_path.exists():
        return passed, issues
    if not manifest_path.is_file():
        return passed, ["snapshot.json 不是文件。"]
    try:
        data = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError) as exc:
        return passed, [f"snapshot.json 无法解析：{exc}"]
    if not isinstance(data, dict):
        return passed, ["snapshot.json 的最外层不是对象。"]
    if data.get("schema_version") != 1:
        issues.append("snapshot.json 的 schema_version 不是 1。")
    manifest_version = data.get("game_version")
    try:
        normalized = normalize_version(manifest_version) if isinstance(manifest_version, str) else None
    except ValueError:
        normalized = None
    if normalized != version:
        issues.append(f"snapshot.json 的 game_version 与请求不一致：{manifest_version!r}")
    if data.get("status") != "complete":
        issues.append("snapshot.json 的 status 不是 complete。")
    manifest_counts = data.get("counts")
    if not isinstance(manifest_counts, dict):
        issues.append("snapshot.json 缺少 counts 对象。")
    else:
        for key in COUNT_KEYS:
            if manifest_counts.get(key) != counts.get(key):
                issues.append(
                    f"snapshot.json 的 counts.{key}={manifest_counts.get(key)!r}，"
                    f"实际为 {counts.get(key)!r}。"
                )
    artifacts = data.get("artifacts")
    if not isinstance(artifacts, dict) or not artifacts:
        issues.append("snapshot.json 缺少非空的 artifacts 对象。")
    else:
        for relative, meta in artifacts.items():
            if not isinstance(relative, str):
                issues.append("snapshot.json 的 artifacts 含非字符串路径。")
                continue
            parts = PurePosixPath(relative).parts
            if not parts or relative.startswith("/") or any(part in ("..", "") for part in parts):
                issues.append(f"snapshot.json 的产物路径不安全：{relative!r}")
                continue
            target = directory.joinpath(*parts)
            if not target.is_file():
                issues.append(f"snapshot.json 登记的产物不存在：{relative}")
                continue
            if not isinstance(meta, dict):
                issues.append(f"snapshot.json 中 {relative} 的元数据不是对象。")
                continue
            if meta.get("bytes") != target.stat().st_size:
                issues.append(f"{relative} 的字节数与 snapshot.json 不一致。")
            if meta.get("sha256") != _sha256(target):
                issues.append(f"{relative} 的 SHA-256 与 snapshot.json 不一致。")
    if not issues:
        passed.append("snapshot.json（清单计数与哈希一致）")
    return passed, issues


def check_snapshot_dir(directory: Path, version: str) -> SnapshotCheck:
    counts = scan_counts(directory)
    passed: list[str] = []
    issues: list[str] = []
    notes: list[str] = []

    readme = directory / "README.md"
    if readme.is_file() and readme.stat().st_size > 0:
        text = readme.read_text(encoding="utf-8", errors="replace")
        if version in text:
            passed.append("README.md（元数据写明版本）")
        else:
            issues.append(f"README.md 没有写明版本 {version}。")
    else:
        issues.append("缺少非空的 README.md（元数据）。")

    dll = directory / "assemblies" / "sts2.dll"
    if dll.is_file() and dll.stat().st_size > 0:
        passed.append(f"assemblies/sts2.dll（{dll.stat().st_size:,} 字节）")
    else:
        issues.append("缺少非空的 assemblies/sts2.dll（程序集）。")

    xml = directory / "assemblies" / "sts2.xml"
    if xml.exists():
        if xml.is_file() and xml.stat().st_size > 0:
            passed.append(f"assemblies/sts2.xml（{xml.stat().st_size:,} 字节）")
        else:
            issues.append("assemblies/sts2.xml 为空或不是文件。")
    elif _xml_required(version):
        issues.append("缺少 assemblies/sts2.xml（0.115.0 起必须与 sts2.dll 同目录）。")

    if counts["decompiled_cs"] > 0:
        passed.append(f"decompiled/（{counts['decompiled_cs']:,} 个 .cs）")
    else:
        issues.append("decompiled/ 中没有 .cs 反编译源码。")

    if counts["localization_files"] > 0 and counts["localization_languages"] > 0:
        passed.append(
            f"localization/（{counts['localization_languages']} 种语言，"
            f"{counts['localization_files']:,} 个文件）"
        )
    else:
        issues.append("localization/ 为空，或没有任何语言目录。")

    if counts["pck_entries"] > 0:
        passed.append(f"filelist.txt（{counts['pck_entries']:,} 条）")
    else:
        issues.append("filelist.txt 缺失或没有条目。")

    if (directory / "snapshot.json").exists():
        manifest_passed, manifest_issues = _check_manifest(directory, version, counts)
        passed.extend(manifest_passed)
        issues.extend(manifest_issues)
    else:
        notes.append("旧快照格式：没有 snapshot.json，按必需资料检查。")

    return SnapshotCheck(
        version=version,
        path=directory,
        status="complete" if not issues else "partial",
        passed=passed,
        issues=issues,
        notes=notes,
        counts=counts,
    )


def check_snapshot(snapshot_root: Path, raw_version: str) -> SnapshotCheck:
    version = normalize_version(raw_version)
    directory = snapshot_root / f"v{version}"
    if not directory.exists():
        return SnapshotCheck(
            version=version,
            path=directory,
            status="missing",
            passed=[],
            issues=[f"快照目录不存在：{directory}"],
            notes=[],
            counts={key: 0 for key in COUNT_KEYS},
        )
    if not directory.is_dir():
        return SnapshotCheck(
            version=version,
            path=directory,
            status="partial",
            passed=[],
            issues=[f"快照路径不是目录：{directory}"],
            notes=[],
            counts={key: 0 for key in COUNT_KEYS},
        )
    return check_snapshot_dir(directory, version)


def format_check(result: SnapshotCheck) -> str:
    labels = {"complete": "完整", "partial": "部分", "missing": "缺失"}
    lines = [
        "参考快照检查",
        f"版本：{result.version}",
        f"目录：{result.path}",
        f"结论：{labels.get(result.status, result.status)}（{result.status}）",
    ]
    if result.counts["decompiled_cs"] or result.counts["localization_files"]:
        lines.append(
            "计数："
            f"源码 {result.counts['decompiled_cs']:,} 个；"
            f"本地化 {result.counts['localization_languages']} 种语言、"
            f"{result.counts['localization_files']:,} 个文件；"
            f"PCK {result.counts['pck_entries']:,} 条。"
        )
    if result.passed:
        lines.append("通过项：")
        lines.extend(f"  - {item}" for item in result.passed)
    if result.issues:
        lines.append("未通过项：")
        lines.extend(f"  - {item}" for item in result.issues)
    if result.notes:
        lines.append("说明：")
        lines.extend(f"  - {item}" for item in result.notes)
    if result.status == "complete":
        lines.append("下一步：这份快照可以作为对应版本的资料依据。")
    elif result.status == "missing":
        lines.append(
            f"下一步：用同一份配置运行 `snapshot create {result.version}`，"
            "从本机同版本游戏文件生成。"
        )
    else:
        lines.append("下一步：核对未通过项。工具不会覆盖已有目录；需要重建时先征求用户意见。")
    return "\n".join(lines)


@dataclass
class SourceInfo:
    directory: Path
    release_info: dict


@dataclass
class CreationResult:
    kind: str
    version: str
    path: Path
    counts: dict[str, int]
    source: Path | None = None
    ilspycmd_version: str | None = None
    notes: list[str] = field(default_factory=list)


def _read_release_info(directory: Path) -> dict:
    path = directory / "release_info.json"
    if not path.is_file():
        raise FileNotFoundError(f"缺少 release_info.json：{path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"release_info.json 无法解析：{exc}") from exc
    if not isinstance(data, dict):
        raise ValueError("release_info.json 的最外层不是对象。")
    return data


def _explicit_source(source_dir: str, version: str) -> SourceInfo:
    directory = Path(source_dir).expanduser().resolve()
    if not directory.is_dir():
        raise BlockedError(f"--source-dir 指定的目录不存在：{directory}")
    try:
        data = _read_release_info(directory)
    except (FileNotFoundError, ValueError) as exc:
        raise BlockedError(f"--source-dir 不能作为版本来源：{directory}（{exc}）") from exc
    raw_version = data.get("version")
    try:
        found = normalize_version(raw_version) if isinstance(raw_version, str) else None
    except ValueError:
        found = None
    if found != version:
        raise BlockedError(
            f"--source-dir 的版本与请求不一致：请求 {version}，来源为 {raw_version!r}（{directory}）。"
        )
    return SourceInfo(directory=directory, release_info=data)


def locate_source(config: Config, version: str) -> tuple[SourceInfo, list[str]]:
    notes: list[str] = []
    matches: list[SourceInfo] = []
    for directory in config.game_dirs:
        if not directory.is_dir():
            notes.append(f"跳过（目录不存在）：{directory}")
            continue
        try:
            data = _read_release_info(directory)
        except (FileNotFoundError, ValueError) as exc:
            notes.append(f"跳过（{exc}）：{directory}")
            continue
        raw_version = data.get("version")
        try:
            found = normalize_version(raw_version) if isinstance(raw_version, str) else None
        except ValueError:
            found = None
        if found is None:
            notes.append(f"跳过（release_info.json 的 version 无效）：{directory}")
        elif found == version:
            matches.append(SourceInfo(directory=directory.resolve(), release_info=data))
        else:
            notes.append(f"跳过（版本为 {found}）：{directory}")
    if not matches:
        detail = "\n".join(f"  - {note}" for note in notes) or "  - 配置的 game_dirs 为空。"
        raise BlockedError(
            f"没有找到版本为 {version} 的本地游戏目录。已查看：\n{detail}\n"
            "请在配置的 game_dirs 中补充该版本的游戏目录，或用 --source-dir 指定。"
        )
    if len(matches) > 1:
        notes.append(f"有 {len(matches)} 个来源都匹配，按配置顺序使用第一个：{matches[0].directory}")
    return matches[0], notes


def _validate_source(source: SourceInfo, version: str) -> tuple[Path, Path, Path | None]:
    directory = source.directory
    pck = directory / "SlayTheSpire2.pck"
    data_dir = directory / "data_sts2_windows_x86_64"
    dll = data_dir / "sts2.dll"
    xml = data_dir / "sts2.xml"
    problems: list[str] = []
    if not pck.is_file() or pck.stat().st_size == 0:
        problems.append(f"缺少非空的 SlayTheSpire2.pck：{pck}")
    if not dll.is_file() or dll.stat().st_size == 0:
        problems.append(f"缺少非空的 sts2.dll：{dll}")
    xml_ok = xml.is_file() and xml.stat().st_size > 0
    if _xml_required(version) and not xml_ok:
        problems.append(
            f"缺少非空的 sts2.xml：{xml}。0.115.0 起反编译必须使用与 DLL 同版本的 XML。"
        )
    if problems:
        raise BlockedError("来源目录不满足生成条件：\n" + "\n".join(f"  - {item}" for item in problems))
    return pck, dll, xml if xml_ok else None


def _resolve_ilspycmd(config: Config) -> str:
    raw = config.ilspycmd
    path = Path(raw)
    if path.is_absolute() or "/" in raw or "\\" in raw:
        if not path.is_file():
            raise BlockedError(f"ilspycmd 不存在：{raw}")
        return str(path)
    found = shutil.which(raw)
    if not found:
        raise BlockedError(f"在 PATH 中找不到 ilspycmd：{raw}")
    return found


def _read_ilspy_version(executable: str) -> str:
    try:
        completed = subprocess.run(
            [executable, "--version"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=30,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise GenerationError(f"无法运行 ilspycmd --version：{exc}") from exc
    output = (completed.stdout or "") + "\n" + (completed.stderr or "")
    if completed.returncode != 0:
        raise GenerationError(
            f"ilspycmd --version 失败，退出码 {completed.returncode}：{output.strip()[:500]}"
        )
    match = re.search(r"ilspycmd:\s*([^\s]+)", output)
    version = match.group(1) if match else None
    if not version:
        match = re.search(r"\d+(?:\.\d+)+", output)
        version = match.group(0) if match else None
    if not version:
        raise GenerationError(f"无法从 ilspycmd --version 输出中读取版本：{output.strip()[:300]}")
    return version


def _run_ilspycmd(
    executable: str,
    source_data_dir: Path,
    staged_dll: Path,
    decompiled_dir: Path,
    logs_dir: Path,
    staging: Path,
) -> tuple[int, Path, Path]:
    logs_dir.mkdir(parents=True, exist_ok=True)
    stdout_path = logs_dir / "ilspycmd.stdout.log"
    stderr_path = logs_dir / "ilspycmd.stderr.log"
    command = [
        executable,
        "-p",
        "-r",
        str(source_data_dir),
        "-o",
        str(decompiled_dir),
        str(staged_dll),
    ]
    (logs_dir / "ilspycmd.command.txt").write_text(
        subprocess.list2cmdline(command) + "\n", encoding="utf-8"
    )
    try:
        with stdout_path.open("w", encoding="utf-8", newline="\n") as stdout_file, stderr_path.open(
            "w", encoding="utf-8", newline="\n"
        ) as stderr_file:
            completed = subprocess.run(
                command,
                stdout=stdout_file,
                stderr=stderr_file,
                cwd=str(staging),
                timeout=ILSPY_TIMEOUT_SECONDS,
            )
    except subprocess.TimeoutExpired as exc:
        with stderr_path.open("a", encoding="utf-8", newline="\n") as stderr_file:
            stderr_file.write(f"\n反编译超时：超过 {ILSPY_TIMEOUT_SECONDS} 秒。\n")
        raise GenerationError(
            f"ilspycmd 反编译超时（{ILSPY_TIMEOUT_SECONDS} 秒）。未完成的 staging 保留在：{staging}"
        ) from exc
    except OSError as exc:
        raise GenerationError(f"无法启动 ilspycmd：{exc}") from exc
    return completed.returncode, stdout_path, stderr_path


def _tail(path: Path, limit: int = 1200) -> str:
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""
    text = text.strip()
    if len(text) <= limit:
        return text
    return text[-limit:]


def _artifact(path: Path) -> dict[str, object]:
    return {"bytes": path.stat().st_size, "sha256": _sha256(path)}


def _render_readme(
    version: str,
    created_at: str,
    source: SourceInfo,
    counts: dict[str, int],
    ilspy_version: str,
    has_xml: bool,
) -> str:
    commit = source.release_info.get("commit", "未记录")
    xml_line = (
        "| `assemblies/sts2.xml` | 与 DLL 同版本的 XML 文档，反编译前与 DLL 同目录 |\n"
        if has_xml
        else ""
    )
    return (
        f"# STS2 参考快照 v{version}\n\n"
        "| 项目 | 内容 |\n"
        "|---|---|\n"
        f"| 游戏版本 | `{version}` |\n"
        f"| 提交 | `{commit}` |\n"
        f"| 来源目录 | `{source.directory.as_posix()}` |\n"
        f"| 生成时间 | {created_at} |\n"
        f"| 生成器 | `autoupdate {__version__}` |\n"
        f"| 反编译器 | `ilspycmd {ilspy_version}` |\n\n"
        "## 内容\n\n"
        "| 路径 | 内容 |\n"
        "|---|---|\n"
        "| `assemblies/sts2.dll` | 来源版本的原样程序集 |\n"
        f"{xml_line}"
        "| `decompiled/` | 由该程序集反编译的 C# 源码 |\n"
        "| `localization/` | 从该版本 PCK 提取的本地化资料 |\n"
        "| `filelist.txt` | PCK 全部条目，每行是路径与字节数 |\n"
        "| `card-index-eng-zhs.json` | 英中卡牌索引（源表缺少卡牌时可以为空） |\n"
        "| `release_info.json` | 来源版本元数据 |\n"
        "| `snapshot.json` | 本快照的计数、产物大小与 SHA-256 |\n\n"
        "## 计数\n\n"
        "| 项目 | 数量 |\n"
        "|---|---:|\n"
        f"| PCK 条目 | {counts['pck_entries']:,} |\n"
        f"| 反编译 `.cs` | {counts['decompiled_cs']:,} |\n"
        f"| 本地化文件 | {counts['localization_files']:,} |\n"
        f"| 本地化语言 | {counts['localization_languages']} |\n"
        f"| 卡牌索引条目 | {counts['card_index_keys']:,} |\n\n"
        "## 说明\n\n"
        "- `decompiled/` 的源码来自 `sts2.dll`；PCK 中的 `src/**/*.cs` 是空占位，不能当作源码。\n"
        "- 从 0.115.0 起，反编译时 `sts2.xml` 必须和 `sts2.dll` 放在同一目录，否则会丢失 XML 文档注释。\n"
    )


def create_snapshot(
    config: Config,
    raw_version: str,
    source_dir: str | None = None,
    echo: Callable[[str], None] = print,
) -> CreationResult:
    version = normalize_version(raw_version)
    existing = check_snapshot(config.snapshot_root, version)
    if existing.status == "complete":
        source_directory: Path | None = None
        recorded_ilspy: str | None = None
        manifest_path = existing.path / "snapshot.json"
        if manifest_path.is_file():
            try:
                recorded = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
                if isinstance(recorded, dict):
                    source_node = recorded.get("source")
                    if isinstance(source_node, dict) and isinstance(source_node.get("directory"), str):
                        source_directory = Path(source_node["directory"])
                    tools_node = recorded.get("tools")
                    if isinstance(tools_node, dict) and isinstance(tools_node.get("ilspycmd"), str):
                        recorded_ilspy = tools_node["ilspycmd"]
            except (OSError, json.JSONDecodeError):
                pass
        return CreationResult(
            kind="already_complete",
            version=version,
            path=existing.path,
            counts=existing.counts,
            source=source_directory,
            ilspycmd_version=recorded_ilspy,
        )
    if existing.path.exists():
        detail = "\n".join(f"  - {item}" for item in existing.issues)
        raise BlockedError(
            f"正式快照目录已存在，但没有通过完整度检查：{existing.path}\n{detail}\n"
            "工具不会覆盖已有目录。请先征求用户意见，再决定如何处理现有目录。"
        )

    notes: list[str] = []
    if source_dir is not None:
        source = _explicit_source(source_dir, version)
    else:
        source, notes = locate_source(config, version)
    for note in notes:
        echo(f"说明：{note}")
    pck, dll, xml = _validate_source(source, version)
    executable = _resolve_ilspycmd(config)
    ilspy_version = _read_ilspy_version(executable)

    staging_root = config.snapshot_root / ".staging"
    staging_root.mkdir(exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    staging = staging_root / f"v{version}-{stamp}-{os.getpid()}"
    staging.mkdir()
    echo(f"来源：{source.directory}")
    echo(f"开始生成 v{version}，临时目录：{staging}")

    try:
        echo("步骤 1/4：复制程序集、XML 和 release_info.json……")
        assemblies = staging / "assemblies"
        assemblies.mkdir()
        shutil.copy2(dll, assemblies / "sts2.dll")
        if xml is not None:
            shutil.copy2(xml, assemblies / "sts2.xml")
        shutil.copy2(source.directory / "release_info.json", staging / "release_info.json")

        echo("步骤 2/4：提取 PCK 的本地化、文件清单和卡牌索引……")
        try:
            extraction = extract_reference_files(pck, staging)
        except PckError as exc:
            raise GenerationError(
                f"PCK 提取失败：{exc}\n未完成的 staging 保留在：{staging}"
            ) from exc
        echo(
            f"  已提取 {extraction.localization_files:,} 个本地化文件，"
            f"{extraction.localization_languages} 种语言；PCK 共 {extraction.pck_entries:,} 条。"
        )

        echo("步骤 3/4：调用 ilspycmd 反编译 sts2.dll……")
        returncode, stdout_path, stderr_path = _run_ilspycmd(
            executable,
            source.directory / "data_sts2_windows_x86_64",
            assemblies / "sts2.dll",
            staging / "decompiled",
            staging / "logs",
            staging,
        )
        if returncode != 0:
            tail = _tail(stderr_path) or _tail(stdout_path)
            raise GenerationError(
                f"ilspycmd 反编译失败，退出码 {returncode}。\n"
                f"日志：{stderr_path}\n{tail}\n未完成的 staging 保留在：{staging}"
            )

        counts = scan_counts(staging)
        if counts["decompiled_cs"] == 0:
            raise GenerationError(
                f"ilspycmd 退出码为 0，但没有产出 .cs 源码。未完成的 staging 保留在：{staging}"
            )

        echo("步骤 4/4：写入 README 与 snapshot.json，并执行完整度自检……")
        created_at = datetime.now().astimezone().isoformat(timespec="seconds")
        has_xml = (staging / "assemblies" / "sts2.xml").is_file()
        (staging / "README.md").write_text(
            _render_readme(version, created_at, source, counts, ilspy_version, has_xml),
            encoding="utf-8",
            newline="\n",
        )
        artifacts_specs = ["assemblies/sts2.dll", "filelist.txt", "README.md"]
        if has_xml:
            artifacts_specs.append("assemblies/sts2.xml")
        artifacts = {item: _artifact(staging / item) for item in artifacts_specs}
        precheck = check_snapshot_dir(staging, version)
        if precheck.status != "complete":
            detail = "\n".join(f"  - {item}" for item in precheck.issues)
            raise GenerationError(
                f"写入清单前的自检没有通过：\n{detail}\n未完成的 staging 保留在：{staging}"
            )
        manifest = {
            "schema_version": 1,
            "game_version": version,
            "status": "complete",
            "created_at": created_at,
            "source": {
                "directory": source.directory.as_posix(),
                "release_info": source.release_info,
                "pck_bytes": pck.stat().st_size,
            },
            "tools": {
                "autoupdate": __version__,
                "ilspycmd": ilspy_version,
                "python": platform.python_version(),
            },
            "counts": counts,
            "artifacts": artifacts,
        }
        (staging / "snapshot.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
            newline="\n",
        )
        self_check = check_snapshot_dir(staging, version)
        if self_check.status != "complete":
            manifest["status"] = "partial"
            (staging / "snapshot.json").write_text(
                json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
                newline="\n",
            )
            detail = "\n".join(f"  - {item}" for item in self_check.issues)
            raise GenerationError(
                f"生成后的自检没有通过：\n{detail}\n未完成的 staging 保留在：{staging}"
            )

        final_path = config.snapshot_root / f"v{version}"
        if final_path.exists():
            raise BlockedError(f"落位前发现正式目录已存在，停止改名：{final_path}")
        staging.rename(final_path)
        verified = check_snapshot_dir(final_path, version)
        return CreationResult(
            kind="created",
            version=version,
            path=final_path,
            counts=verified.counts,
            source=source.directory,
            ilspycmd_version=ilspy_version,
            notes=notes,
        )
    except (GenerationError, BlockedError):
        raise
    except Exception as exc:
        # 保留真实异常类型，让入口按内部错误返回 1，并把 staging 位置附在堆栈后。
        exc.add_note(f"未完成的 staging 保留在：{staging}")
        raise
