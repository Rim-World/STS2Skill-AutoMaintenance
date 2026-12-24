"""AutoUpdate 第一版命令行。"""

from __future__ import annotations

import argparse
import sys
import traceback

from . import __version__
from .config import Config, ConfigError
from .snapshots import (
    BlockedError,
    CreationResult,
    GenerationError,
    check_snapshot,
    create_snapshot,
    format_check,
    normalize_version,
)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="autoupdate.py",
        description="AutoUpdate 第一版工具：检查与生成《杀戮尖塔 2》参考快照。",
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


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    try:
        config = Config.load(args.config)
        if args.command == "snapshot":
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
    except ConfigError as exc:
        print(f"配置错误：{exc}", file=sys.stderr)
        return 2
    except BlockedError as exc:
        print(f"已阻塞，没有生成快照：{exc}", file=sys.stderr)
        return 3
    except GenerationError as exc:
        print(f"生成失败：{exc}", file=sys.stderr)
        return 4
    except KeyboardInterrupt:
        print("已中断。", file=sys.stderr)
        return 1
    except Exception:
        traceback.print_exc()
        print("内部错误：命令没有完成。上面的堆栈用于定位问题。", file=sys.stderr)
        return 1
    return 1
