"""通过本机 gh 访问 GitHub Release。"""

from __future__ import annotations

import json
import os
import re
import subprocess
import tempfile
from pathlib import Path
from urllib.parse import quote

from .errors import GitHubError

REPO_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")


def _run_gh(arguments: list[str], timeout: int = 120) -> subprocess.CompletedProcess[bytes]:
    env = os.environ.copy()
    env.update(
        {
            "GH_PROMPT_DISABLED": "1",
            "NO_COLOR": "1",
            "GIT_TERMINAL_PROMPT": "0",
        }
    )
    try:
        return subprocess.run(
            ["gh", *arguments],
            capture_output=True,
            timeout=timeout,
            check=False,
            env=env,
        )
    except FileNotFoundError as exc:
        raise GitHubError("未找到 gh 命令；请先安装并登录 GitHub CLI") from exc
    except subprocess.TimeoutExpired as exc:
        raise GitHubError(f"gh 命令超时：{' '.join(arguments)}") from exc


def _stderr_text(completed: subprocess.CompletedProcess[bytes]) -> str:
    return completed.stderr.decode("utf-8", errors="replace").strip()


def _error_text(completed: subprocess.CompletedProcess[bytes]) -> str:
    parts = [
        completed.stderr.decode("utf-8", errors="replace").strip(),
        completed.stdout.decode("utf-8", errors="replace").strip(),
    ]
    return next((part for part in parts if part), "无错误输出")[:800]


def _api_request(
    method: str,
    endpoint: str,
    *,
    payload: dict | None = None,
    input_path: Path | None = None,
    headers: list[str] | None = None,
    timeout: int = 120,
) -> subprocess.CompletedProcess[bytes]:
    arguments = ["api", "--method", method, endpoint]
    for header in headers or []:
        arguments.extend(["--header", header])
    temp_path: Path | None = None
    try:
        if payload is not None:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                suffix=".json",
                delete=False,
                newline="\n",
            ) as handle:
                json.dump(payload, handle, ensure_ascii=False)
                temp_path = Path(handle.name)
            input_path = temp_path
        if input_path is not None:
            arguments.extend(["--input", str(input_path)])
        return _run_gh(arguments, timeout=timeout)
    finally:
        if temp_path is not None:
            try:
                temp_path.unlink()
            except OSError:
                pass


def _api_json(
    method: str,
    endpoint: str,
    *,
    payload: dict | None = None,
    input_path: Path | None = None,
    headers: list[str] | None = None,
    timeout: int = 120,
) -> dict:
    completed = _api_request(
        method,
        endpoint,
        payload=payload,
        input_path=input_path,
        headers=headers,
        timeout=timeout,
    )
    if completed.returncode != 0:
        raise GitHubError(
            f"GitHub API 请求失败（{method} {endpoint}）：{_error_text(completed)}"
        )
    try:
        result = json.loads(completed.stdout.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise GitHubError(f"无法解析 GitHub API 返回内容：{exc}") from exc
    if not isinstance(result, dict):
        raise GitHubError("GitHub API 返回内容不是 JSON 对象")
    return result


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


def create_draft_release(
    repo: str,
    tag: str,
    commit: str,
    title: str,
    body: str,
) -> dict:
    repo = validate_repo(repo)
    payload = {
        "tag_name": tag,
        "target_commitish": commit,
        "name": title,
        "body": body,
        "draft": True,
        "prerelease": False,
    }
    release = _api_json("POST", f"repos/{repo}/releases", payload=payload)
    release_id = release.get("id")
    if not isinstance(release_id, int):
        raise GitHubError("GitHub API 创建草稿 Release 后未返回 id")
    return release


def upload_release_asset(
    repo: str,
    release_id: int,
    zip_path: Path,
    asset_name: str,
) -> dict:
    repo = validate_repo(repo)
    zip_path = Path(zip_path)
    if not zip_path.is_file():
        raise GitHubError(f"待上传的发布包不存在：{zip_path}")
    endpoint = (
        f"https://uploads.github.com/repos/{repo}/releases/{release_id}/assets"
        f"?name={quote(asset_name, safe='')}"
    )
    completed = _api_request(
        "POST",
        endpoint,
        input_path=zip_path,
        headers=["Content-Type: application/zip"],
    )
    if completed.returncode != 0:
        raise GitHubError(
            f"上传 Release 资产失败（{asset_name}）：{_error_text(completed)}"
        )
    try:
        asset = json.loads(completed.stdout.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise GitHubError(f"无法解析上传资产的返回内容：{exc}") from exc
    if not isinstance(asset, dict) or not isinstance(asset.get("id"), int):
        raise GitHubError("上传 Release 资产后未返回有效资产信息")
    return asset


def get_release(repo: str, release_id: int) -> dict:
    repo = validate_repo(repo)
    return _api_json("GET", f"repos/{repo}/releases/{release_id}")


def download_release_asset(repo: str, asset_id: int) -> bytes:
    repo = validate_repo(repo)
    completed = _api_request(
        "GET",
        f"repos/{repo}/releases/assets/{asset_id}",
        headers=["Accept: application/octet-stream"],
        timeout=180,
    )
    if completed.returncode != 0:
        raise GitHubError(
            f"下载 Release 资产失败（asset {asset_id}）：{_error_text(completed)}"
        )
    if not completed.stdout:
        raise GitHubError(f"下载 Release 资产 {asset_id} 得到空内容")
    return completed.stdout


def publish_release(repo: str, release_id: int) -> dict:
    repo = validate_repo(repo)
    return _api_json(
        "PATCH",
        f"repos/{repo}/releases/{release_id}",
        payload={"draft": False, "make_latest": "true"},
    )


def delete_release(repo: str, release_id: int) -> None:
    repo = validate_repo(repo)
    completed = _api_request("DELETE", f"repos/{repo}/releases/{release_id}")
    if completed.returncode != 0:
        raise GitHubError(
            f"删除草稿 Release 失败（release {release_id}）：{_error_text(completed)}"
        )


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
