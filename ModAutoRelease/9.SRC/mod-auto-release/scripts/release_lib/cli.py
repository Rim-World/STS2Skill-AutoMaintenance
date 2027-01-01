"""ModAutoRelease 命令行解析与报告。"""

from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path

from . import __version__
from . import release_publish
from .description_guard import MAX_CHANGED_DIGITS
from .description_guard import check as description_check
from .description_guard import snapshot as description_snapshot
from .errors import ReleaseUsageError, ReleaseVerificationError
from .github_release import (
    download_asset,
    find_release,
    infer_repo_from_git,
    select_runtime_asset,
)
from .package_check import (
    check_zip_data,
    check_zip_file,
    create_package,
    render_result,
)
from .readme_check import check_readme


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="release.py",
        description="ModAutoRelease 发布技能工具：description 字节护栏、README 检查、发布包核对与打包。",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"mod-auto-release {__version__}",
    )
    top = parser.add_subparsers(dest="group", required=True)

    description = top.add_parser("description", help="description 快照与修改检查")
    description_sub = description.add_subparsers(dest="action", required=True)
    for action, help_text in (
        ("snapshot", "修改前保存 description 快照"),
        ("check", "对照快照检查 description 改动"),
    ):
        command = description_sub.add_parser(action, help=help_text)
        command.add_argument("--mod-root", required=True, help="目标 mod 仓库根目录")
        command.add_argument("--state", help="快照文件路径（默认在系统临时目录）")

    readme = top.add_parser("readme", help="README 检查")
    readme_sub = readme.add_subparsers(dest="action", required=True)
    readme_check = readme_sub.add_parser("check", help="检查双语 README 的必需结构")
    readme_check.add_argument("--mod-root", required=True, help="目标 mod 仓库根目录")

    release = top.add_parser("release", help="GitHub 发布包核对、打包与新版本发布")
    release_sub = release.add_subparsers(dest="action", required=True)
    release_check = release_sub.add_parser("check", help="核对 GitHub 发布包或本地 zip")
    release_check.add_argument("--installed-mod", required=True, help="游戏 mods 目录下已安装的 mod 文件夹")
    release_check.add_argument("--zip-file", help="本地 zip 路径；提供时不访问 GitHub")
    release_check.add_argument("--mod-root", help="目标 mod 仓库根目录，用于推断 GitHub 仓库")
    release_check.add_argument("--repo", help="GitHub 仓库 owner/name")
    release_check.add_argument("--tag", help="Release tag；省略时使用 latest")
    release_check.add_argument("--asset", help="要核对的 Release 资产名；省略时自动选择一个 mod 压缩包")

    release_package = release_sub.add_parser("package", help="从已安装目录生成正确的发布 zip")
    release_package.add_argument("--installed-mod", required=True, help="游戏 mods 目录下已安装的 mod 文件夹")
    release_package.add_argument("--output", required=True, help="输出的 zip 路径；已存在时拒绝覆盖")

    publish_parser = release_sub.add_parser(
        "publish",
        help="创建新标签与草稿 Release，核对在线资产后发布并回读",
    )
    publish_parser.add_argument("--mod-root", required=True, help="目标 mod 仓库根目录")
    publish_parser.add_argument("--installed-mod", required=True, help="已安装的 mod 文件夹")
    publish_parser.add_argument("--tag", help="新标签；默认为 v<清单版本>")
    publish_parser.add_argument("--title", help="Release 标题；默认为 <清单名称> <版本>")
    publish_parser.add_argument("--notes", help="Release 说明正文")
    publish_parser.add_argument("--notes-file", help="从 UTF-8 文件读取 Release 说明正文")
    publish_parser.add_argument("--asset-name", help="运行包资产名；默认为 <安装文件夹>.<标签>.zip")
    return parser


def _handle_description(args: argparse.Namespace) -> int:
    if args.action == "snapshot":
        state_path, file_count, markdown_count = description_snapshot(args.mod_root, args.state)
        print(f"description snapshot 已保存：{state_path}")
        print(f"文件总数：{file_count} 个；.md 文件：{markdown_count} 个")
        print("改完 description 后运行 description check。")
        return 0

    result = description_check(args.mod_root, args.state)
    print(f"description check：{Path(args.mod_root).resolve()}")
    for report in result.reports:
        if report.unchanged:
            print(f"- description/{report.relative_path}：未改动")
        else:
            digits_flag = "是" if report.digits_only else "否"
            print(
                f"- description/{report.relative_path}：改动 {report.changed_digits} 字节（上限 {MAX_CHANGED_DIGITS}），仅数字：{digits_flag}"
            )
    if result.passed:
        print("结果：通过")
        return 0
    print("结果：失败")
    print("问题：")
    for issue in result.issues:
        print(f"- {issue}")
    return 1


def _handle_readme(args: argparse.Namespace) -> int:
    result = check_readme(args.mod_root)
    print(f"README 检查：{Path(args.mod_root).resolve()}")
    if result.passed:
        print("结果：通过")
    else:
        print("结果：失败")
        print("问题：")
        for issue in result.issues:
            print(f"- {issue}")
    for warning in result.warnings:
        print(f"- {warning}")
    return 0 if result.passed else 1


def _handle_release_check(args: argparse.Namespace) -> int:
    header: list[str] = []
    if args.zip_file:
        result = check_zip_file(args.zip_file, args.installed_mod)
        header.append(f"本地压缩包：{Path(args.zip_file).resolve()}")
        header.append(f"已安装 mod：{Path(args.installed_mod).resolve()}")
    else:
        repo = args.repo
        if not repo:
            if not args.mod_root:
                raise ReleaseUsageError("在线核对需要 --repo，或提供 --mod-root 读取 git 远程仓库")
            repo = infer_repo_from_git(args.mod_root)
        release = find_release(repo, args.tag)
        tag_name = release.get("tagName")
        assets = release.get("assets", [])
        asset = select_runtime_asset(assets, args.asset)
        asset_name = asset.get("name")
        if not isinstance(asset_name, str):
            raise ReleaseUsageError("Release 资产缺少名称")
        data = download_asset(repo, tag_name if isinstance(tag_name, str) else None, asset_name)
        expected_size = asset.get("size")
        if isinstance(expected_size, int) and expected_size != len(data):
            raise ReleaseUsageError(
                f"下载字节数与 Release 记录不一致：记录 {expected_size}，实际 {len(data)}"
            )
        result = check_zip_data(data, args.installed_mod)
        header.extend(
            [
                f"GitHub Release：{repo} @ {tag_name}",
                f"资产：{asset_name}（{len(data)} 字节，SHA-256：{hashlib.sha256(data).hexdigest().upper()}）",
                f"已安装 mod：{Path(args.installed_mod).resolve()}",
            ]
        )
    print(render_result(result, header))
    return 0 if result.passed else 1


def _handle_release_package(args: argparse.Namespace) -> int:
    result = create_package(args.installed_mod, args.output)
    print(f"已生成发布包：{result.output_path}")
    print(f"顶层目录：{result.top_name}/")
    print(f"文件：{result.file_count} 个；大小：{result.size} 字节")
    print(f"已排除 .pdb：{result.excluded_pdb} 个")
    print(f"SHA-256：{result.sha256.upper()}")
    print("校验：通过（顶层布局、文件集合与内容均与已安装 mod 运行文件一致，不含 .pdb）")
    return 0


def _handle_release_publish(args: argparse.Namespace) -> int:
    result = release_publish.publish_new_release(
        args.mod_root,
        args.installed_mod,
        tag=args.tag,
        title=args.title,
        notes=args.notes,
        notes_file=args.notes_file,
        asset_name=args.asset_name,
    )
    print(result.render())
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.group == "description":
            return _handle_description(args)
        if args.group == "readme":
            return _handle_readme(args)
        if args.group == "release":
            if args.action == "check":
                return _handle_release_check(args)
            if args.action == "package":
                return _handle_release_package(args)
            return _handle_release_publish(args)
    except ReleaseVerificationError as exc:
        print(f"核对失败：{exc}", file=sys.stderr)
        return 1
    except ReleaseUsageError as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 2
    except OSError as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 2
    parser.error("未知命令")
    return 2
