"""通过 GitHub 官方接口只读查询一个依赖仓库的最新版本。"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime
from urllib.parse import quote

from .versions import SemVer, parse_semver


REPO_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
HTTP_STATUS_RE = re.compile(r"HTTP\s+([0-9]{3})\b")
HTTP_TIMEOUT_SECONDS = 20


@dataclass(frozen=True)
class ApiResponse:
    payload: object | None
    status: int | None
    error: str | None
    fallback_note: str | None = None


@dataclass(frozen=True)
class UpstreamInfo:
    status: str
    version: str | None
    source_kind: str | None
    source_url: str | None
    queried_at: str
    error: str | None = None
    fallback_note: str | None = None


def _short_error(text: str, limit: int = 500) -> str:
    compact = " ".join(text.split())
    return compact if len(compact) <= limit else compact[: limit - 3] + "..."


def _status_from_gh_error(text: str) -> int | None:
    match = HTTP_STATUS_RE.search(text)
    return int(match.group(1)) if match else None


@dataclass
class GitHubApi:
    """官方 REST 封装；优先已登录的 gh，否则匿名 HTTPS。"""

    gh_executable: str | None = field(
        default_factory=lambda: shutil.which("gh")
    )

    def get_json(self, endpoint: str) -> ApiResponse:
        if self.gh_executable:
            gh_response = self._get_with_gh(endpoint)
            if gh_response.status in (200, 404):
                return gh_response
            fallback = self._get_with_urllib(endpoint)
            gh_reason = gh_response.error or (
                f"HTTP {gh_response.status}"
                if gh_response.status is not None
                else "gh api 查询失败"
            )
            if fallback.status in (200, 404):
                return ApiResponse(
                    payload=fallback.payload,
                    status=fallback.status,
                    error=fallback.error,
                    fallback_note=f"gh api 不可用（{gh_reason}），已回退匿名 HTTPS。",
                )
            fallback_reason = fallback.error or (
                f"HTTP {fallback.status}"
                if fallback.status is not None
                else "匿名 HTTPS 查询失败"
            )
            return ApiResponse(
                payload=None,
                status=fallback.status if fallback.status is not None else gh_response.status,
                error=f"{gh_reason}；回退匿名 HTTPS 也失败：{fallback_reason}",
                fallback_note=None,
            )
        return self._get_with_urllib(endpoint)

    def _get_with_gh(self, endpoint: str) -> ApiResponse:
        env = os.environ.copy()
        env["GH_PROMPT_DISABLED"] = "1"
        env["NO_COLOR"] = "1"
        try:
            completed = subprocess.run(
                [self.gh_executable or "gh", "api", endpoint],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=HTTP_TIMEOUT_SECONDS,
                env=env,
                check=False,
            )
        except subprocess.TimeoutExpired:
            return ApiResponse(None, None, f"gh api 超时（{HTTP_TIMEOUT_SECONDS} 秒）")
        except OSError as exc:
            return ApiResponse(None, None, f"无法运行 gh：{exc}")
        if completed.returncode == 0:
            try:
                payload = json.loads(completed.stdout)
            except json.JSONDecodeError as exc:
                return ApiResponse(None, None, f"gh api 返回的不是合法 JSON：{exc}")
            return ApiResponse(payload, 200, None)
        error_text = (completed.stderr or completed.stdout or "").strip()
        if not error_text:
            error_text = f"gh api 退出码 {completed.returncode}"
        status = _status_from_gh_error(error_text)
        detail = _short_error(error_text)
        if status is not None:
            detail = f"HTTP {status}：{detail}"
        return ApiResponse(None, status, f"gh api 失败：{detail}")

    def _get_with_urllib(self, endpoint: str) -> ApiResponse:
        url = f"https://api.github.com/{endpoint}"
        request = urllib.request.Request(
            url,
            headers={
                "Accept": "application/vnd.github+json",
                "User-Agent": "AutoUpdate/0.4.0-dev",
                "X-GitHub-Api-Version": "2022-11-28",
            },
        )
        try:
            with urllib.request.urlopen(request, timeout=HTTP_TIMEOUT_SECONDS) as response:
                raw = response.read()
                status = getattr(response, "status", 200)
            try:
                payload = json.loads(raw.decode("utf-8"))
            except (UnicodeError, json.JSONDecodeError) as exc:
                return ApiResponse(None, status, f"GitHub REST 返回的不是合法 JSON：{exc}")
            return ApiResponse(payload, int(status), None)
        except urllib.error.HTTPError as exc:
            return ApiResponse(None, exc.code, f"GitHub REST HTTP {exc.code}：{exc.reason}")
        except (urllib.error.URLError, OSError, TimeoutError) as exc:
            return ApiResponse(None, None, f"GitHub REST 请求失败：{_short_error(str(exc))}")


def _display_version(raw: str) -> str:
    text = raw.strip()
    return text[1:] if text[:1] in ("v", "V") else text


def _unknown(repo: str, queried_at: str, error: str) -> UpstreamInfo:
    return UpstreamInfo(
        status="unknown",
        version=None,
        source_kind=None,
        source_url=None,
        queried_at=queried_at,
        error=f"{repo}：{error}",
    )


def choose_highest_tag(tags: object) -> tuple[str, SemVer] | None:
    """从一个 JSON 标签数组中选最高合法 SemVer，保留原标签文本。"""

    if not isinstance(tags, list):
        return None
    best: tuple[str, SemVer] | None = None
    for item in tags:
        if not isinstance(item, dict):
            continue
        name = item.get("name")
        if not isinstance(name, str):
            continue
        parsed = parse_semver(name)
        if parsed is None:
            continue
        if best is None or parsed > best[1]:
            best = (name, parsed)
    return best


def query_latest(
    repo: str,
    *,
    api: GitHubApi | None = None,
    now: datetime | None = None,
) -> UpstreamInfo:
    """查询仓库最新正式 Release；没有 Release 时回退到最高 SemVer 标签。"""

    queried_at = (now or datetime.now().astimezone()).isoformat(timespec="seconds")
    if not isinstance(repo, str) or not REPO_RE.fullmatch(repo):
        return _unknown(str(repo), queried_at, "仓库地址必须是 owner/repo，未发出查询。")

    client = api or GitHubApi()
    response = client.get_json(f"repos/{repo}/releases/latest")
    if response.status == 200:
        if not isinstance(response.payload, dict):
            return _unknown(repo, queried_at, "最新 Release 的返回值不是 JSON 对象。")
        tag = response.payload.get("tag_name")
        if not isinstance(tag, str) or parse_semver(tag) is None:
            return _unknown(
                repo, queried_at, f"最新 Release 的标签不是合法 SemVer：{tag!r}。"
            )
        html_url = response.payload.get("html_url")
        if not isinstance(html_url, str) or not html_url:
            html_url = f"https://github.com/{repo}/releases/tag/{quote(tag, safe='')}"
        return UpstreamInfo(
            status="ok",
            version=_display_version(tag),
            source_kind="release",
            source_url=html_url,
            queried_at=queried_at,
            error=None,
            fallback_note=response.fallback_note,
        )

    if response.status != 404:
        detail = response.error or (
            f"GitHub API 返回 HTTP {response.status}"
            if response.status is not None
            else "GitHub API 查询失败"
        )
        return _unknown(repo, queried_at, detail)

    tags_response = client.get_json(f"repos/{repo}/tags?per_page=100")
    if tags_response.status != 200:
        detail = tags_response.error or (
            f"GitHub 标签接口返回 HTTP {tags_response.status}"
            if tags_response.status is not None
            else "GitHub 标签接口查询失败"
        )
        return _unknown(repo, queried_at, f"最新 Release 查询返回 404；标签查询失败：{detail}")
    best = choose_highest_tag(tags_response.payload)
    if best is None:
        return _unknown(repo, queried_at, "没有 Release，也没有可比较的 SemVer 标签。")
    tag, _ = best
    return UpstreamInfo(
        status="ok",
        version=_display_version(tag),
        source_kind="tag",
        source_url=f"https://github.com/{repo}/tree/{quote(tag, safe='')}",
        queried_at=queried_at,
        error=None,
        fallback_note=tags_response.fallback_note or response.fallback_note,
    )
