"""AutoUpdate 初版命令行。"""

from __future__ import annotations

import argparse
import sys
import traceback
from pathlib import Path

from . import __version__
from .config import Config, ConfigError
from .dependencies import (
    DependencyBlockedError,
    check_dependencies,
    render_dependency_report,
)
from .diffing import (
    DiffBlockedError,
    ReportOutputError,
    compare_snapshots,
    format_diff_summary,
    render_diff,
    write_diff_report,
)
from .snapshots import (
    BlockedError,
    CreationResult,
    GenerationError,
    check_snapshot,
    create_snapshot,
    format_check,
)
from .versions import normalize_version


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="autoupdate.py",
        description=(
            "AutoUpdate 初版工具：检查与生成《杀戮尖塔 2》参考快照、"
            "比较版本差异、汇总依赖事实。"
        ),
    )
    parser.add_argument(
        "--config",
        metavar="PATH",
        help="本地配置文件路径；省略时读取环境变量 MOD_AUTO_UPDATE_CONFIG 或默认位置。",
    )
    parser.add_argument("--version", action="version", version=f"autoupdate {__version__}")
    subparsers = parser.add_subparsers(dest="command", required=True)

    snapshot = subparsers.add_parser("snapshot", help="检查或生成指定版本的参考快照。")
    actions = snapshot.add_subparsers(dest="snapshot_action", required=True)
    check = actions.add_parser("check", help="只读检查一个版本的参考快照是否完整。")
    check.add_argument("version", help="游戏版本号，例如 0.115.0 或 v0.115.0")
    create = actions.add_parser("create", help="从本机同版本游戏文件生成参考快照。")
    create.add_argument("version", help="游戏版本号，例如 0.115.0 或 v0.115.0")
    create.add_argument(
        "--source-dir",
        metavar="DIR",
        help="明确指定与版本匹配的游戏目录；省略时按配置的 game_dirs 顺序查找。",
    )

    diff = subparsers.add_parser("diff", help="比较两个完整参考快照的源码、本地化键和资源路径。")
    diff.add_argument("old_version", help="旧版本号，例如 0.114.0")
    diff.add_argument("new_version", help="新版本号，例如 0.115.0")
    diff.add_argument(
        "--output",
        metavar="FILE",
        help="把完整报告写入一个尚不存在的新文件；省略时完整报告输出到标准输出。",
    )
    diff.add_argument(
        "--mod-root",
        metavar="DIR",
        help="可选；指定目标 mod 仓库，按静态文本和标识符只保留命中交集。",
    )

    deps = subparsers.add_parser("deps", help="检查目标 mod 的依赖事实（只读）。")
    deps_actions = deps.add_subparsers(dest="deps_action", required=True)
    deps_check = deps_actions.add_parser(
        "check", help="汇总清单声明、工程引用、本机安装版本和上游版本。"
    )
    deps_check.add_argument(
        "--root",
        metavar="DIR",
        help="目标 mod 仓库或包含 9.SRC 的目录；省略时使用当前目录。",
    )
    return parser


def _print_creation(result: CreationResult) -> None:
    if result.kind == "already_complete":
        print("参考快照已完整，未修改任何文件。")
        print(f"版本：{result.version}")
        print(f"目录：{result.path}")
        print(
            f"计数：源码 {result.counts['decompiled_cs']:,} 个；"
            f"本地化 {result.counts['localization_languages']} 种语言、"
            f"{result.counts['localization_files']:,} 个文件；"
            f"PCK {result.counts['pck_entries']:,} 条。"
        )
        if result.source is not None:
            print(f"来源：{result.source}")
        else:
            print("来源：旧快照没有 snapshot.json，未记录。")
        if result.ilspycmd_version:
            print(f"反编译器：ilspycmd {result.ilspycmd_version}")
        else:
            print("反编译器：旧快照没有 snapshot.json，未记录。")
        return
    print("已完成：生成参考快照并通过完整度自检。")
    print(f"版本：{result.version}")
    print(f"快照目录：{result.path}")
    print(f"来源：{result.source}")
    print(f"反编译器：ilspycmd {result.ilspycmd_version}")
    print(
        f"计数：源码 {result.counts['decompiled_cs']:,} 个；"
        f"本地化 {result.counts['localization_languages']} 种语言、"
        f"{result.counts['localization_files']:,} 个文件；"
        f"PCK {result.counts['pck_entries']:,} 条；"
        f"卡牌索引 {result.counts['card_index_keys']:,} 条。"
    )
    print("下一步：可以继续阅读新快照的 decompiled/ 或运行 snapshot check 复查。")


def _run_snapshot(args: argparse.Namespace, config: Config) -> int:
    try:
        version = normalize_version(args.version)
    except ValueError as exc:
        print(f"参数错误：{exc}", file=sys.stderr)
        return 2
    if args.snapshot_action == "check":
        result = check_snapshot(config.snapshot_root, version)
        print(format_check(result))
        return 0 if result.status == "complete" else 4
    result = create_snapshot(config, version, source_dir=args.source_dir)
    _print_creation(result)
    return 0


def _run_diff(args: argparse.Namespace, config: Config) -> int:
    try:
        report = compare_snapshots(
            config.snapshot_root,
            args.old_version,
            args.new_version,
            mod_root=args.mod_root,
        )
    except ValueError as exc:
        print(f"参数错误：{exc}", file=sys.stderr)
        return 2
    except DiffBlockedError as exc:
        print(f"已阻塞，没有比较：{exc}", file=sys.stderr)
        return 3
    if args.output:
        try:
            output = write_diff_report(report, args.output)
        except ReportOutputError as exc:
            print(f"参数错误：{exc}", file=sys.stderr)
            return 2
        print(format_diff_summary(report, output))
    else:
        print(render_diff(report), end="")
    return report.exit_code


def _run_deps(args: argparse.Namespace, config: Config) -> int:
    target = Path(args.root).expanduser() if args.root else Path.cwd()
    try:
        report = check_dependencies(target, config)
    except DependencyBlockedError as exc:
        print(f"已阻塞，没有检查依赖：{exc}", file=sys.stderr)
        return 3
    print(render_dependency_report(report), end="")
    return report.exit_code


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    try:
        config = Config.load(args.config)
        if args.command == "snapshot":
            try:
                return _run_snapshot(args, config)
            except BlockedError as exc:
                print(f"已阻塞，没有生成快照：{exc}", file=sys.stderr)
                return 3
            except GenerationError as exc:
                print(f"生成失败：{exc}", file=sys.stderr)
                return 4
        if args.command == "diff":
            return _run_diff(args, config)
        if args.command == "deps":
            return _run_deps(args, config)
    except ConfigError as exc:
        print(f"配置错误：{exc}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("已中断。", file=sys.stderr)
        return 1
    except (OSError, ValueError, TypeError, RuntimeError, LookupError):
        traceback.print_exc()
        print("内部错误：命令没有完成。上面的堆栈用于定位问题。", file=sys.stderr)
        return 1
    return 1
