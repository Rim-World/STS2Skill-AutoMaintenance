"""通过本机 gh 访问 GitHub Release。"""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

from .errors import GitHubError

REPO_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")


def _run_gh(arguments: list[str], timeout: int = 120) -> subprocess.CompletedProcess[bytes]:
    try:
        return subprocess.run(
            ["gh", *arguments],
            capture_output=True,
            timeout=timeout,
            check=False,
        )
    except FileNotFoundError as exc:
        raise GitHubError("未找到 gh 命令；请先安装并登录 GitHub CLI") from exc
    except subprocess.TimeoutExpired as exc:
        raise GitHubError(f"gh 命令超时：{' '.join(arguments)}") from exc


def _stderr_text(completed: subprocess.CompletedProcess[bytes]) -> str:
    return completed.stderr.decode("utf-8", errors="replace").strip()


def validate_repo(repo: str) -> str:
    repo = repo.strip()
    if not REPO_RE.match(repo):
        raise GitHubError(f"仓库格式应为 owner/name：{repo}")
    return repo


def find_release(repo: str, tag: str | None = None) -> dict:
    repo = validate_repo(repo)
    arguments = ["release", "view", "-R", repo]
    if tag:
        arguments.append(tag)
    arguments.extend(["--json", "tagName,assets"])
    completed = _run_gh(arguments)
    if completed.returncode != 0:
        detail = _stderr_text(completed)
        raise GitHubError(f"无法读取 GitHub Release（{repo}）：{detail}")
    try:
        payload = json.loads(completed.stdout.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise GitHubError(f"无法解析 GitHub Release 返回内容：{exc}") from exc
    if not isinstance(payload, dict) or not isinstance(payload.get("assets"), list):
        raise GitHubError("GitHub Release 返回内容缺少 assets")
    return payload


def select_runtime_asset(assets: list[dict], explicit: str | None = None) -> dict:
    if explicit:
        for asset in assets:
            if asset.get("name") == explicit:
                return asset
        raise GitHubError(f"Release 中找不到资产：{explicit}")
    candidates: list[dict] = []
    for asset in assets:
        name = asset.get("name")
        if not isinstance(name, str):
            continue
        lowered = name.lower()
        if not lowered.endswith(".zip"):
            continue
        if "source" in lowered or "源码" in name:
            continue
        candidates.append(asset)
    if not candidates:
        raise GitHubError(
            "Release 中没有可核对的 mod 压缩包（已排除名称含 source 或 源码 的源码包）"
        )
    if len(candidates) > 1:
        names = "、".join(str(item.get("name")) for item in candidates)
        raise GitHubError(f"存在多个候选 mod 压缩包，请用 --asset 指定：{names}")
    return candidates[0]


def download_asset(repo: str, tag: str | None, asset_name: str) -> bytes:
    repo = validate_repo(repo)
    arguments = ["release", "download", "-R", repo]
    if tag:
        arguments.append(tag)
    arguments.extend(["--pattern", asset_name, "--output", "-"])
    completed = _run_gh(arguments)
    if completed.returncode != 0:
        detail = _stderr_text(completed)
        raise GitHubError(f"无法下载发布包 {asset_name}：{detail}")
    if not completed.stdout:
        raise GitHubError(f"下载发布包 {asset_name} 得到空内容")
    return completed.stdout


def infer_repo_from_git(mod_root_value: str | Path) -> str:
    mod_root = Path(mod_root_value)
    if not mod_root.exists():
        raise GitHubError(f"目标 mod 目录不存在：{mod_root}")
    try:
        completed = subprocess.run(
            ["git", "-C", str(mod_root), "remote", "get-url", "origin"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=30,
            check=False,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired) as exc:
        raise GitHubError(f"无法调用 git 读取远程仓库：{exc}") from exc
    if completed.returncode != 0:
        raise GitHubError(f"无法读取目标 mod 的 git 远程仓库：{completed.stderr.strip()}")
    url = completed.stdout.strip()
    match = re.match(r"^https?://github\.com/([^/]+)/([^/]+?)(?:\.git)?/?$", url)
    if not match:
        match = re.match(r"^git@github\.com:([^/]+)/([^/]+?)(?:\.git)?$", url)
    if not match:
        raise GitHubError(f"无法从远程地址识别 GitHub 仓库：{url}")
    return validate_repo(f"{match.group(1)}/{match.group(2)}")
