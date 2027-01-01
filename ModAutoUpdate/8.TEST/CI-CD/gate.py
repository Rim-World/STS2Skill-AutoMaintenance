#!/usr/bin/env python3
"""本地 pre-commit 门禁：按暂存内容选择文档快速检查或代码全套检查。"""

from __future__ import annotations

import json
import io
import os
import posixpath
import re
import shutil
import subprocess
import sys
import tempfile
import time
import argparse
import zipfile
import zlib
from pathlib import Path, PurePosixPath
from urllib.parse import unquote


DOC_SUFFIXES = {".md", ".markdown", ".txt", ".rst"}
SKIP_DIFF_SUFFIXES = {
    ".zip",
    ".png",
    ".jpg",
    ".jpeg",
    ".gif",
    ".ico",
    ".dll",
    ".exe",
    ".pck",
}
PRIVACY_PATH_EXTENSIONS = {
    ".pem",
    ".key",
    ".pfx",
    ".p12",
    ".jks",
    ".keystore",
    ".kdbx",
}
DIRECT_DELETE_ARTIFACT_EXTENSIONS = {
    ".odex",
    ".oat",
    ".vdex",
    ".art",
    ".smali",
    ".idb",
    ".i64",
    ".bndb",
    ".dmp",
    ".hprof",
    ".core",
    ".il",
}
TRACE_NAMES = {".ds_store", ".zcodeignore", ".workbuddy"}
ALLOWED_USER_SEGMENTS = {
    "you",
    "yourname",
    "your-name",
    "your_name",
    "user",
    "username",
    "example",
    "public",
    "test",
    "runner",
    "shared",
    "sample",
    "demo",
    "<user>",
    "<name>",
    "%username%",
    "${username}",
    "{username}",
    "...",
    "…",
}
WINDOWS_PROFILE_RE = re.compile(
    r"(?i)\b[A-Z]:[\\/]+Users[\\/]+([^\\/\s\"'<>|]+)"
)
POSIX_PROFILE_RE = re.compile(
    r"(?<![\w.:/])/(?:home|Users)/([^/\s\"'<>|]+)"
)
GENERIC_SECRET_RE = re.compile(
    r"""(?ix)\b(?:password|passwd|pwd|secret|token|api[_-]?key|access[_-]?key)\b
        \s*[:=]\s*["']([^"'\r\n]{8,})["']"""
)
SECRET_PATTERNS = [
    ("GitHub 访问令牌", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b")),
    ("GitHub 细粒度令牌", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b")),
    ("API 密钥样式", re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b")),
    ("云服务访问密钥样式", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("协作平台令牌样式", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b")),
    (
        "私钥标记",
        re.compile(
            r"-----BEGIN (?:RSA |EC |OPENSSH |DSA |ENCRYPTED )?PRIVATE KEY-----"
        ),
    ),
    ("URL 内嵌凭据", re.compile(r"https?://[^/\s:@]+:[^/\s@]+@")),
]
HUNK_RE = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@")
FENCE_START_RE = re.compile(r"^\s{0,3}(`{3,}|~{3,})")
INLINE_CODE_RE = re.compile(r"`+[^`\n]*`+")
LINK_RE = re.compile(
    r"""!?\[[^\]\n]*\]\(\s*(<[^>\n]+>|[^)\s]+)(?:\s+(?:"[^"\n]*"|'[^'\n]*'))?\s*\)"""
)
SCHEME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")
MAX_REPORTED_ERRORS = 30
MAX_PRIVACY_SCAN_BYTES = 20 * 1024 * 1024
MAX_ZIP_DEPTH = 2


class GateFailure(Exception):
    """门禁自身无法继续执行时的错误。"""


def run_command(
    args: list[str],
    cwd: Path,
    env: dict[str, str] | None = None,
    timeout: int = 60,
) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(
            args,
            cwd=cwd,
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            check=False,
        )
    except FileNotFoundError as exc:
        raise GateFailure(f"找不到命令：{args[0]}") from exc
    except subprocess.TimeoutExpired as exc:
        raise GateFailure(f"命令执行超过 {timeout} 秒：{' '.join(args[:3])}") from exc


def git(
    repo: Path,
    *args: str,
    check: bool = True,
    env: dict[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    cp = run_command(["git", *args], cwd=repo, env=env)
    if check and cp.returncode != 0:
        detail = (cp.stdout + cp.stderr).strip()
        raise GateFailure(f"Git 命令失败：git {' '.join(args)}\n{detail}")
    return cp


def print_errors(errors: list[str]) -> None:
    for error in errors[:MAX_REPORTED_ERRORS]:
        print(f"  - {error}")
    if len(errors) > MAX_REPORTED_ERRORS:
        print(f"  - 另有 {len(errors) - MAX_REPORTED_ERRORS} 处未列出")


def repo_root() -> Path:
    cp = run_command(["git", "rev-parse", "--show-toplevel"], cwd=Path.cwd())
    if cp.returncode != 0:
        raise GateFailure(f"当前目录不在 Git 仓库中。\n{(cp.stdout + cp.stderr).strip()}")
    return Path(cp.stdout.strip()).resolve()


def changed_paths(root: Path, *extra: str) -> list[str]:
    cp = git(
        root,
        "diff",
        "--cached",
        "--name-only",
        "-z",
        "--no-renames",
        *extra,
    )
    return [item for item in cp.stdout.split("\0") if item]


def export_index_snapshot(root: Path, destination: Path) -> None:
    prefix = destination.as_posix().rstrip("/") + "/"
    git(root, "checkout-index", "--all", "--force", f"--prefix={prefix}")


def blocked_path_reason(path: str) -> str | None:
    pure = PurePosixPath(path)
    parts = [part.lower() for part in pure.parts]
    name = pure.name.lower()
    suffix = pure.suffix.lower()
    if name == ".env" or name.startswith(".env."):
        return "环境变量文件可能含本机机密"
    if "privacy" in parts:
        return "PRIVACY 目录不得入库或上传"
    if any(part in TRACE_NAMES for part in parts):
        return "工具工作痕迹不得入库"
    if suffix in PRIVACY_PATH_EXTENSIONS:
        return "证书或密钥文件"
    if suffix in DIRECT_DELETE_ARTIFACT_EXTENSIONS:
        return "规则禁止上传的二进制或反编译产物"
    if name == "memory.raw" or name.endswith(("_dump.bin", "_unpacked.bin")):
        return "规则禁止上传的转储文件"
    return None


def is_placeholder_user(segment: str) -> bool:
    lowered = segment.strip("\"'`").lower()
    return lowered in ALLOWED_USER_SEGMENTS


def looks_placeholder_secret(value: str) -> bool:
    lowered = value.strip().lower()
    if lowered.startswith(
        (
            "your",
            "example",
            "placeholder",
            "changeme",
            "change-me",
            "change_me",
            "dummy",
            "sample",
            "redacted",
        )
    ):
        return True
    return any(
        marker in lowered
        for marker in ("...", "…", "<", "${", "{{", "***", "xxxx", "****")
    )


def privacy_labels_for_line(line: str) -> list[str]:
    labels: list[str] = []
    for match in WINDOWS_PROFILE_RE.finditer(line):
        if not is_placeholder_user(match.group(1)):
            labels.append("疑似本地用户目录")
            break
    if "疑似本地用户目录" not in labels:
        for match in POSIX_PROFILE_RE.finditer(line):
            if not is_placeholder_user(match.group(1)):
                labels.append("疑似本地用户目录")
                break
    for label, pattern in SECRET_PATTERNS:
        if pattern.search(line) and label not in labels:
            labels.append(label)
    match = GENERIC_SECRET_RE.search(line)
    if match and not looks_placeholder_secret(match.group(1)):
        if "疑似密钥或口令样式" not in labels:
            labels.append("疑似密钥或口令样式")
    return labels


def check_whitespace(root: Path) -> bool:
    cp = git(root, "diff", "--cached", "--check", "--no-renames", check=False)
    if cp.returncode == 0:
        print("[通过] 暂存差异空白检查")
        return True
    detail = (cp.stdout + cp.stderr).strip().splitlines()
    errors = [line for line in detail if line.strip()] or [
        f"git diff --cached --check 退出码 {cp.returncode}"
    ]
    print(f"[失败] 暂存差异空白检查（{len(errors)} 处）")
    print_errors(errors)
    return False


def added_lines_for_file(root: Path, relpath: str) -> list[tuple[int, str]]:
    cp = git(
        root,
        "--literal-pathspecs",
        "diff",
        "--cached",
        "--unified=0",
        "--no-color",
        "--no-ext-diff",
        "--no-textconv",
        "--no-renames",
        "--",
        relpath,
    )
    lines: list[tuple[int, str]] = []
    in_hunk = False
    new_line = 0
    for raw in cp.stdout.splitlines():
        match = HUNK_RE.match(raw)
        if match:
            new_line = int(match.group(1))
            in_hunk = True
            continue
        if not in_hunk:
            continue
        if raw.startswith("+"):
            lines.append((new_line, raw[1:]))
            new_line += 1
        elif raw.startswith(" "):
            new_line += 1
    return lines


def check_privacy(root: Path, non_deleted: list[str]) -> bool:
    errors: list[str] = []
    for relpath in non_deleted:
        reason = blocked_path_reason(relpath)
        if reason:
            errors.append(f"{relpath}：禁止提交路径（{reason}）")
    for relpath in non_deleted:
        if PurePosixPath(relpath).suffix.lower() in SKIP_DIFF_SUFFIXES:
            continue
        for lineno, line in added_lines_for_file(root, relpath):
            for label in privacy_labels_for_line(line):
                errors.append(f"{relpath}:{lineno}：{label}")
    if errors:
        print(f"[失败] 隐私检查（{len(errors)} 处）")
        print_errors(errors)
        return False
    print("[通过] 隐私检查（新增行与变更路径）")
    return True


def scan_text_privacy(location: str, data: bytes, errors: list[str]) -> None:
    if len(data) > MAX_PRIVACY_SCAN_BYTES:
        errors.append(
            f"{location}：超过隐私扫描上限（{len(data)} 字节，上限 {MAX_PRIVACY_SCAN_BYTES}）"
        )
        return
    text = data.decode("utf-8-sig", errors="ignore")
    for lineno, line in enumerate(text.splitlines(), start=1):
        for label in privacy_labels_for_line(line):
            errors.append(f"{location}:{lineno}：{label}")


def scan_zip_privacy(
    location: str, data: bytes, errors: list[str], depth: int = 0
) -> None:
    if depth > MAX_ZIP_DEPTH:
        errors.append(f"{location}：嵌套压缩包超过扫描深度")
        return
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            for info in archive.infolist():
                if info.is_dir():
                    continue
                member_location = f"{location}!{info.filename}"
                if info.file_size > MAX_PRIVACY_SCAN_BYTES:
                    errors.append(
                        f"{member_location}：超过隐私扫描上限（{info.file_size} 字节）"
                    )
                    continue
                try:
                    member = archive.read(info)
                except (
                    zipfile.BadZipFile,
                    OSError,
                    RuntimeError,
                    NotImplementedError,
                    EOFError,
                    ValueError,
                    zlib.error,
                ) as exc:
                    errors.append(
                        f"{member_location}：无法读取压缩包成员（{type(exc).__name__}）"
                    )
                    continue
                if info.filename.lower().endswith(".zip"):
                    scan_zip_privacy(member_location, member, errors, depth + 1)
                else:
                    scan_text_privacy(member_location, member, errors)
    except (zipfile.BadZipFile, OSError, ValueError) as exc:
        errors.append(f"{location}：无法扫描压缩包（{type(exc).__name__}）")


def check_snapshot_privacy(snapshot: Path) -> bool:
    errors: list[str] = []
    file_count = 0
    zip_count = 0
    for path in sorted(snapshot.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(snapshot).as_posix()
        data = path.read_bytes()
        if path.suffix.lower() == ".zip":
            zip_count += 1
            scan_zip_privacy(rel, data, errors)
        else:
            file_count += 1
            scan_text_privacy(rel, data, errors)
    if errors:
        print(f"[失败] 隐私检查（全量内容，{len(errors)} 处）")
        print_errors(errors)
        return False
    print(
        f"[通过] 隐私检查（全量内容：{file_count} 个文件，{zip_count} 个压缩包）"
    )
    return True


def collect_tree_entries(snapshot: Path) -> set[str]:
    entries: set[str] = set()
    for path in snapshot.rglob("*"):
        rel = path.relative_to(snapshot).as_posix()
        entries.add(rel)
        parent = PurePosixPath(rel).parent
        while str(parent) not in ("", "."):
            entries.add(parent.as_posix())
            parent = parent.parent
    return entries


def check_markdown_links(snapshot: Path) -> bool:
    entries = collect_tree_entries(snapshot)
    markdown_files = sorted(
        path
        for path in snapshot.rglob("*")
        if path.is_file() and path.suffix.lower() in {".md", ".markdown"}
    )
    errors: list[str] = []
    links_checked = 0
    for path in markdown_files:
        rel = path.relative_to(snapshot).as_posix()
        try:
            text = path.read_text(encoding="utf-8-sig")
        except UnicodeDecodeError as exc:
            errors.append(f"{rel}：不是合法 UTF-8（{exc}）")
            continue
        fence: tuple[str, int] | None = None
        for lineno, line in enumerate(text.splitlines(), start=1):
            if fence is not None:
                fence_char, fence_len = fence
                stripped = line.strip()
                if (
                    stripped.startswith(fence_char * fence_len)
                    and set(stripped) == {fence_char}
                ):
                    fence = None
                continue
            fence_match = FENCE_START_RE.match(line)
            if fence_match:
                fence_marker = fence_match.group(1)
                fence = (fence_marker[0], len(fence_marker))
                continue
            visible = INLINE_CODE_RE.sub("", line)
            for link_match in LINK_RE.finditer(visible):
                target = link_match.group(1).strip()
                if target.startswith("<") and target.endswith(">"):
                    target = target[1:-1].strip()
                if (
                    not target
                    or target.startswith("#")
                    or target.startswith("//")
                    or SCHEME_RE.match(target)
                ):
                    continue
                path_part = target.split("#", 1)[0].split("?", 1)[0]
                path_part = unquote(path_part).replace("\\", "/")
                if not path_part:
                    continue
                links_checked += 1
                if path_part.startswith("/"):
                    candidate = path_part.lstrip("/")
                else:
                    candidate = posixpath.join(posixpath.dirname(rel), path_part)
                candidate = posixpath.normpath(candidate)
                if candidate == ".." or candidate.startswith("../"):
                    errors.append(f"{rel}:{lineno} -> {target}：指向仓库外")
                elif candidate not in entries:
                    errors.append(f"{rel}:{lineno} -> {target}：目标不存在")
    if errors:
        print(f"[失败] Markdown 相对链接检查（{len(errors)} 处）")
        print_errors(errors)
        return False
    print(
        f"[通过] Markdown 相对链接检查（{len(markdown_files)} 个文件，"
        f"{links_checked} 条相对链接）"
    )
    return True


def run_pylint(
    snapshot: Path,
    relative_paths: list[str],
) -> tuple[int, list[str]]:
    """对暂存快照中的 Python 文件运行项目配置的 Pylint。"""

    config = snapshot / ".pylintrc"
    if not config.is_file():
        return 0, [
            "Pylint 配置缺失：暂存快照缺少 .pylintrc，"
            "无法执行 Python 静态检查"
        ]
    if not relative_paths:
        return 0, []
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONUTF8"] = "1"
    try:
        completed = run_command(
            [
                sys.executable,
                "-B",
                "-m",
                "pylint",
                "--rcfile",
                str(config),
                "--output-format=json2",
                "--reports=n",
                "--score=n",
                "--persistent=n",
                "--jobs=1",
                "--",
                *relative_paths,
            ],
            cwd=snapshot,
            env=env,
            timeout=180,
        )
    except GateFailure as exc:
        return 0, [f"Pylint 无法运行：{exc}"]
    stdout = completed.stdout.strip()
    detail = (completed.stderr or completed.stdout).strip()
    if not stdout:
        message = detail.splitlines()[0] if detail else f"退出码 {completed.returncode}"
        return 0, [f"Pylint 没有返回诊断数据：{message}"]
    try:
        payload = json.loads(stdout)
    except json.JSONDecodeError as exc:
        if "No module named pylint" in detail:
            return 0, [
                "Pylint 未安装：请在当前 Python 环境运行 "
                "python -m pip install -r "
                "ModAutoUpdate/8.TEST/CI-CD/requirements.txt"
            ]
        message = detail.splitlines()[0] if detail else f"退出码 {completed.returncode}"
        return 0, [f"Pylint 输出无法解析（{exc}）：{message}"]
    messages = payload.get("messages") if isinstance(payload, dict) else None
    if not isinstance(messages, list):
        return 0, ["Pylint 输出缺少 messages 列表"]
    errors: list[str] = []
    for message in messages:
        if not isinstance(message, dict):
            errors.append("Pylint 输出含无法识别的诊断项")
            continue
        path = message.get("path", "?")
        line = message.get("line", 0)
        message_id = message.get("messageId", "?")
        symbol = message.get("symbol", "")
        text = message.get("message", "")
        suffix = f" ({symbol})" if symbol else ""
        errors.append(f"{path}:{line}: {message_id} {text}{suffix}")
    if completed.returncode != 0 and not errors:
        message = detail.splitlines()[0] if detail else f"退出码 {completed.returncode}"
        errors.append(f"Pylint 执行失败：{message}")
    return len(relative_paths), errors


def lint_json(rel: str, path: Path, errors: list[str]) -> None:
    try:
        text = path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError as exc:
        errors.append(f"{rel}：不是合法 UTF-8（{exc}）")
        return
    try:
        json.loads(text)
    except json.JSONDecodeError as exc:
        errors.append(f"{rel}:{exc.lineno}：JSON 语法错误（{exc.msg}）")


def lint_powershell_files(snapshot: Path, files: list[Path]) -> list[str]:
    runner = shutil.which("pwsh") or shutil.which("powershell")
    if not runner:
        return ["PowerShell 语法检查：找不到 pwsh 或 powershell"]
    if not files:
        return []
    with tempfile.TemporaryDirectory(prefix="autoupdate-pslint-") as tmp_name:
        tmp = Path(tmp_name)
        helper = tmp / "parse.ps1"
        manifest = tmp / "files.txt"
        helper.write_text(
            "\n".join(
                [
                    "$ErrorActionPreference = 'Stop'",
                    "$paths = Get-Content -LiteralPath $args[0] -Encoding UTF8",
                    "$failed = $false",
                    "foreach ($p in $paths) {",
                    "  $tokens = $null",
                    "  $errors = $null",
                    "  [System.Management.Automation.Language.Parser]::ParseFile($p, [ref]$tokens, [ref]$errors) | Out-Null",
                    "  if ($errors -and $errors.Count -gt 0) {",
                    "    Write-Output ('FILE=' + $p)",
                    "    foreach ($item in $errors) { Write-Output ('  ' + $item.Message) }",
                    "    $failed = $true",
                    "  }",
                    "}",
                    "if ($failed) { exit 1 }",
                    "",
                ]
            ),
            encoding="utf-8",
        )
        manifest.write_text(
            "\n".join(str(path) for path in files) + "\n", encoding="utf-8"
        )
        cp = run_command(
            [
                runner,
                "-NoProfile",
                "-NonInteractive",
                "-File",
                str(helper),
                str(manifest),
            ],
            cwd=snapshot,
            timeout=60,
        )
    if cp.returncode == 0:
        return []
    detail = (cp.stdout + cp.stderr).strip()
    lines = [line for line in detail.splitlines() if line.strip()]
    if not lines:
        lines = [f"PowerShell 解析器退出码 {cp.returncode}"]
    return [f"PowerShell 语法错误：{line.strip()}" for line in lines[:20]]


def check_code_lint(snapshot: Path) -> bool:
    errors: list[str] = []
    python_files: list[str] = []
    json_count = 0
    ps_files: list[Path] = []
    for path in sorted(snapshot.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(snapshot).as_posix()
        suffix = path.suffix.lower()
        if suffix == ".py":
            python_files.append(rel)
        elif suffix == ".json":
            json_count += 1
            lint_json(rel, path, errors)
        elif suffix == ".ps1":
            ps_files.append(path)
    py_count, pylint_errors = run_pylint(snapshot, python_files)
    errors.extend(pylint_errors)
    errors.extend(lint_powershell_files(snapshot, ps_files))
    if errors:
        print(f"[失败] 代码静态检查（Pylint、JSON、PowerShell，{len(errors)} 处）")
        print_errors(errors)
        return False
    print(
        f"[通过] 代码静态检查（Pylint 检查 {py_count} 个 Python 文件，"
        f"JSON 解析 {json_count} 个，PowerShell 语法 {len(ps_files)} 个）"
    )
    return True


def check_cli_smoke(snapshot: Path) -> bool:
    entry = (
        snapshot
        / "ModAutoUpdate"
        / "9.SRC"
        / "mod-auto-update"
        / "scripts"
        / "autoupdate.py"
    )
    if not entry.is_file():
        print("[失败] 命令行冒烟（1 处）")
        print_errors([f"缺少入口：{entry.relative_to(snapshot).as_posix()}"])
        return False
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONUTF8"] = "1"
    cp = run_command(
        [sys.executable, "-B", str(entry), "--version"],
        cwd=snapshot,
        env=env,
        timeout=60,
    )
    if cp.returncode != 0:
        output = (cp.stdout + cp.stderr).strip()
        detail = f"autoupdate.py --version 退出码 {cp.returncode}"
        if output:
            detail += f"：{output.splitlines()[-1]}"
        print("[失败] 命令行冒烟（1 处）")
        print_errors([detail])
        return False
    version_text = cp.stdout.strip() or "（无版本输出）"
    print(f"[通过] 命令行冒烟（autoupdate --version：{version_text}）")
    return True


def main() -> int:
    parser = argparse.ArgumentParser(
        description="按暂存内容运行本地 pre-commit 门禁。"
    )
    parser.parse_args()
    started = time.monotonic()
    try:
        root = repo_root()
        if git(root, "ls-files", "-u", "-z").stdout:
            raise GateFailure("存在未解决的合并冲突，无法导出暂存快照。")
        staged = changed_paths(root, "--diff-filter=ACMRD")
        if not staged:
            print("本地门禁：没有暂存的改动，跳过。")
            return 0
        non_deleted = changed_paths(root, "--diff-filter=ACMR")
        fast_mode = all(
            PurePosixPath(path).suffix.lower() in DOC_SUFFIXES for path in staged
        )
        mode_name = "快速模式" if fast_mode else "全套模式"
        reason = "仅文档改动" if fast_mode else "检测到非文档改动"
        print(f"本地门禁：{mode_name}（{reason}）")
        static_ok = True
        static_ok = check_whitespace(root) and static_ok
        static_ok = check_privacy(root, non_deleted) and static_ok
        with tempfile.TemporaryDirectory(prefix="autoupdate-gate-") as tmp_name:
            snapshot = Path(tmp_name)
            export_index_snapshot(root, snapshot)
            static_ok = check_snapshot_privacy(snapshot) and static_ok
            static_ok = check_markdown_links(snapshot) and static_ok
            lint_ok = True
            if not fast_mode:
                lint_ok = check_code_lint(snapshot)
            if not static_ok or not lint_ok:
                print("本地门禁：失败，已拒绝本次提交。修复后重新暂存并提交。")
                return 1
            if not fast_mode and not check_cli_smoke(snapshot):
                print("本地门禁：失败，已拒绝本次提交。修复后重新暂存并提交。")
                return 1
        elapsed = time.monotonic() - started
        print(f"本地门禁：通过（{mode_name}，耗时 {elapsed:.2f} 秒）")
        return 0
    except GateFailure as exc:
        print(f"[失败] 本地门禁无法完成\n  - {exc}")
        print("本地门禁：失败，已拒绝本次提交。")
        return 1


if __name__ == "__main__":
    sys.exit(main())
