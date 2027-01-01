"""新版本 GitHub Release 发布流程。"""

from __future__ import annotations

import hashlib
import json
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

from . import github_release
from .errors import ReleaseUsageError, ReleaseVerificationError
from .package_check import PackageBuildResult, check_zip_data, create_package


@dataclass(frozen=True)
class ModManifest:
    """已安装 mod 清单中的发布信息。"""

    mod_id: str
    name: str
    version: str


@dataclass(frozen=True)
class PublishResult:
    """新版本 Release 的发布结果。"""

    repo: str
    tag: str
    release_id: int
    html_url: str
    asset_name: str
    asset_bytes: int
    sha256: str
    file_count: int
    excluded_pdb: int

    def render(self) -> str:
        """生成面向用户的发布结果文本。"""
        lines = [
            f"发布完成：{self.repo} @ {self.tag}",
            f"Release：{self.html_url or '（GitHub 未返回链接）'}",
            f"资产：{self.asset_name}（{self.asset_bytes} 字节，SHA-256：{self.sha256.upper()}）",
            f"文件：{self.file_count} 个；已排除 .pdb：{self.excluded_pdb} 个",
            "结果：发布前草稿核对与发布后回读均通过",
        ]
        return "\n".join(lines)


def _run_git(
    mod_root: Path,
    arguments: list[str],
    timeout: int = 120,
) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(
            ["git", "-C", str(mod_root), *arguments],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            check=False,
        )
    except FileNotFoundError as exc:
        raise ReleaseUsageError("未找到 git 命令") from exc
    except subprocess.TimeoutExpired as exc:
        raise ReleaseUsageError(f"git 命令超时：{' '.join(arguments)}") from exc


def _git_stdout(mod_root: Path, arguments: list[str]) -> str:
    completed = _run_git(mod_root, arguments)
    if completed.returncode != 0:
        detail = (completed.stderr or completed.stdout).strip()
        raise ReleaseUsageError(f"git 命令失败（{' '.join(arguments)}）：{detail}")
    return completed.stdout.strip()


def read_installed_manifest(installed_mod_value: str | Path) -> ModManifest:
    """读取已安装 mod 顶层清单中的 id、显示名和版本号。"""
    installed_mod = Path(installed_mod_value)
    if not installed_mod.is_dir():
        raise ReleaseUsageError(f"已安装 mod 目录不存在：{installed_mod}")
    installed_mod = installed_mod.resolve()
    candidates: list[tuple[Path, dict]] = []
    for path in sorted(installed_mod.glob("*.json")):
        if not path.is_file():
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8-sig"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            continue
        if not isinstance(data, dict):
            continue
        version = data.get("version")
        if (
            isinstance(data.get("id"), str)
            and data["id"].strip()
            and isinstance(version, (str, int, float))
            and str(version).strip()
        ):
            candidates.append((path, data))
    if not candidates:
        raise ReleaseUsageError(
            f"无法识别已安装 mod 清单（需要含 id 与 version 的顶层 JSON）：{installed_mod}"
        )
    if len(candidates) > 1:
        names = "、".join(path.name for path, _ in candidates)
        raise ReleaseUsageError(f"已安装 mod 目录中有多个可能的清单 JSON：{names}")
    _, data = candidates[0]
    name = data.get("name")
    display_name = (
        name.strip() if isinstance(name, str) and name.strip() else installed_mod.name
    )
    return ModManifest(
        mod_id=data["id"].strip(),
        name=display_name,
        version=str(data["version"]).strip(),
    )


def resolve_tag(manifest: ModManifest, tag: str | None) -> str:
    """确定新版本标签；默认在清单版本号前加 v。"""
    if tag is not None:
        tag = tag.strip()
        if not tag:
            raise ReleaseUsageError("标签不得为空")
        return tag
    version = manifest.version
    if version[:1].lower() == "v":
        version = version[1:]
    return f"v{version}"


def resolve_asset_name(
    installed_mod: Path,
    tag: str,
    asset_name: str | None,
) -> str:
    """确定运行包资产名；默认使用安装文件夹名与标签。"""
    if asset_name is None:
        return f"{installed_mod.name}.{tag}.zip"
    asset_name = asset_name.strip()
    if (
        not asset_name
        or "/" in asset_name
        or "\\" in asset_name
        or Path(asset_name).name != asset_name
        or not asset_name.lower().endswith(".zip")
        or asset_name.startswith(".")
    ):
        raise ReleaseUsageError(f"资产名必须是单个 .zip 文件名：{asset_name!r}")
    return asset_name


def resolve_title(manifest: ModManifest, title: str | None) -> str:
    """确定 Release 标题。"""
    if title is not None and title.strip():
        return title.strip()
    return f"{manifest.name} {manifest.version}"


def _resolve_notes(notes: str | None, notes_file: str | Path | None) -> str:
    if notes is not None and notes_file is not None:
        raise ReleaseUsageError("--notes 与 --notes-file 只能提供一个")
    if notes_file is None:
        return notes or ""
    path = Path(notes_file)
    if not path.is_file():
        raise ReleaseUsageError(f"说明文件不存在：{path}")
    try:
        return path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as exc:
        raise ReleaseUsageError(f"无法读取说明文件：{path}（{exc}）") from exc


def _validate_tag(mod_root: Path, tag: str) -> None:
    completed = _run_git(mod_root, ["check-ref-format", f"refs/tags/{tag}"])
    if completed.returncode != 0:
        raise ReleaseUsageError(f"标签名不符合 Git 规则：{tag}")


def _git_synced_head(mod_root: Path) -> tuple[str, str]:
    branch = _git_stdout(mod_root, ["rev-parse", "--abbrev-ref", "HEAD"])
    if branch == "HEAD":
        raise ReleaseUsageError("当前处于游离 HEAD，无法确认远端分支")
    head = _git_stdout(mod_root, ["rev-parse", "HEAD"])
    reference = f"refs/heads/{branch}"
    completed = _run_git(mod_root, ["ls-remote", "--exit-code", "origin", reference])
    if completed.returncode == 2:
        raise ReleaseUsageError(f"远端 origin 没有分支：{branch}")
    if completed.returncode != 0:
        detail = (completed.stderr or completed.stdout).strip()
        raise ReleaseUsageError(f"无法读取远端分支 {branch}：{detail}")
    fields = completed.stdout.split()
    remote_head = fields[0] if fields else ""
    if remote_head != head:
        raise ReleaseUsageError(
            f"本地分支尚未与远端同步：本地 {head[:12]}，远端 {remote_head[:12] or '缺失'}"
        )
    return branch, head


def _tag_state(mod_root: Path, tag: str) -> tuple[bool, bool]:
    local = (
        _run_git(mod_root, ["rev-parse", "-q", "--verify", f"refs/tags/{tag}"]).returncode
        == 0
    )
    completed = _run_git(
        mod_root,
        ["ls-remote", "--tags", "origin", f"refs/tags/{tag}"],
    )
    if completed.returncode != 0:
        detail = (completed.stderr or completed.stdout).strip()
        raise ReleaseUsageError(f"无法读取远端标签 {tag}：{detail}")
    return local, bool(completed.stdout.strip())


def _create_tag(mod_root: Path, tag: str, head: str) -> None:
    completed = _run_git(mod_root, ["tag", tag, head])
    if completed.returncode != 0:
        detail = (completed.stderr or completed.stdout).strip()
        raise ReleaseUsageError(f"创建标签失败（{tag}）：{detail}")
    completed = _run_git(mod_root, ["push", "origin", f"refs/tags/{tag}"])
    if completed.returncode != 0:
        detail = (completed.stderr or completed.stdout).strip()
        _run_git(mod_root, ["tag", "-d", tag])
        raise ReleaseUsageError(f"推送标签失败（{tag}）：{detail}")


def _rollback_tag(mod_root: Path, tag: str) -> None:
    _run_git(mod_root, ["push", "origin", f":refs/tags/{tag}"])
    _run_git(mod_root, ["tag", "-d", tag])


def _verify_release_asset(
    repo: str,
    release_id: int,
    asset_name: str,
    build: PackageBuildResult,
    installed_mod: Path,
    *,
    stage: str,
    expect_draft: bool,
) -> dict:
    release = github_release.get_release(repo, release_id)
    if bool(release.get("draft")) != expect_draft:
        expected = "草稿" if expect_draft else "已发布"
        raise ReleaseVerificationError(f"{stage}失败：Release 状态不是{expected}")
    assets = [
        item
        for item in release.get("assets", [])
        if isinstance(item, dict) and item.get("name") == asset_name
    ]
    if len(assets) != 1:
        raise ReleaseVerificationError(
            f"{stage}失败：Release 中资产 {asset_name} 数量为 {len(assets)}"
        )
    asset = assets[0]
    if asset.get("size") != build.size:
        raise ReleaseVerificationError(
            f"{stage}失败：资产大小不一致（远端 {asset.get('size')}，本地 {build.size}）"
        )
    digest = asset.get("digest")
    expected_digest = f"sha256:{build.sha256}"
    if isinstance(digest, str) and digest.lower() != expected_digest.lower():
        raise ReleaseVerificationError(f"{stage}失败：资产摘要不一致（{digest}）")
    asset_id = asset.get("id")
    if not isinstance(asset_id, int):
        raise ReleaseVerificationError(f"{stage}失败：资产缺少 id")
    data = github_release.download_release_asset(repo, asset_id)
    if len(data) != build.size:
        raise ReleaseVerificationError(
            f"{stage}失败：下载大小不一致（远端 {len(data)}，本地 {build.size}）"
        )
    actual_sha = hashlib.sha256(data).hexdigest()
    if actual_sha != build.sha256:
        raise ReleaseVerificationError(
            f"{stage}失败：下载内容 SHA-256 不一致（{actual_sha}）"
        )
    check = check_zip_data(data, installed_mod, expected_top=build.top_name)
    if not check.passed:
        details = "；".join(check.issues[:8])
        raise ReleaseVerificationError(f"{stage}失败：{details}")
    return release


def publish_new_release(
    mod_root_value: str | Path,
    installed_mod_value: str | Path,
    *,
    tag: str | None = None,
    title: str | None = None,
    notes: str | None = None,
    notes_file: str | Path | None = None,
    asset_name: str | None = None,
) -> PublishResult:
    """创建新标签与草稿 Release，核对在线资产后发布并再次回读。"""
    mod_root = Path(mod_root_value).resolve()
    installed_mod = Path(installed_mod_value).resolve()
    manifest = read_installed_manifest(installed_mod)
    repo = github_release.infer_repo_from_git(mod_root)
    resolved_tag = resolve_tag(manifest, tag)
    _validate_tag(mod_root, resolved_tag)
    resolved_asset = resolve_asset_name(installed_mod, resolved_tag, asset_name)
    resolved_title = resolve_title(manifest, title)
    body = _resolve_notes(notes, notes_file)
    _, head = _git_synced_head(mod_root)
    local_tag, remote_tag = _tag_state(mod_root, resolved_tag)
    if local_tag or remote_tag:
        where = "本地" if local_tag else "远端"
        raise ReleaseUsageError(f"标签已存在（{where}）：{resolved_tag}；不得复用旧标签")

    _create_tag(mod_root, resolved_tag, head)
    release_id: int | None = None
    published = False
    try:
        with tempfile.TemporaryDirectory(prefix="mod-release-publish-") as temp_name:
            zip_path = Path(temp_name) / resolved_asset
            build = create_package(installed_mod, zip_path)
            draft = github_release.create_draft_release(
                repo,
                resolved_tag,
                head,
                resolved_title,
                body,
            )
            draft_id = draft.get("id")
            if not isinstance(draft_id, int):
                raise ReleaseUsageError("GitHub API 创建草稿 Release 后未返回 id")
            release_id = draft_id
            github_release.upload_release_asset(
                repo,
                release_id,
                zip_path,
                resolved_asset,
            )
            _verify_release_asset(
                repo,
                release_id,
                resolved_asset,
                build,
                installed_mod,
                stage="草稿前核对",
                expect_draft=True,
            )
            github_release.publish_release(repo, release_id)
            published = True
            final_release = _verify_release_asset(
                repo,
                release_id,
                resolved_asset,
                build,
                installed_mod,
                stage="发布后核对",
                expect_draft=False,
            )
    except Exception:
        if release_id is not None and not published:
            try:
                release = github_release.get_release(repo, release_id)
                published = not bool(release.get("draft"))
            except Exception:  # pylint: disable=broad-exception-caught
                published = False
        if not published:
            if release_id is not None:
                try:
                    github_release.delete_release(repo, release_id)
                except Exception:  # pylint: disable=broad-exception-caught
                    pass
            _rollback_tag(mod_root, resolved_tag)
        raise

    html_url = final_release.get("html_url", "") if isinstance(final_release, dict) else ""
    return PublishResult(
        repo=repo,
        tag=resolved_tag,
        release_id=release_id or 0,
        html_url=html_url if isinstance(html_url, str) else "",
        asset_name=resolved_asset,
        asset_bytes=build.size,
        sha256=build.sha256,
        file_count=build.file_count,
        excluded_pdb=build.excluded_pdb,
    )
