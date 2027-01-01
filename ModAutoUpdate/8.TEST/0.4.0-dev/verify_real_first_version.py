#!/usr/bin/env python3
"""在真实参考快照和 18 个活跃 mod 上只读验证初版工具。"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path


HERE = Path(__file__).resolve().parent
AUTOUPDATE_DIR = HERE.parents[1]
MOD_ROOT = AUTOUPDATE_DIR.parent.parent
TOOL = AUTOUPDATE_DIR / "9.SRC" / "mod-auto-update" / "scripts" / "autoupdate.py"
REFERENCE_ROOT = MOD_ROOT / "STS2-Reference" / "01-References" / "STS2"


def run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-B", str(TOOL), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        cwd=str(AUTOUPDATE_DIR),
        check=False,
    )


def state_of_9_src(mod: Path) -> list[tuple[str, int, int]]:
    source = mod / "9.SRC"
    if not source.is_dir():
        return []
    return [
        (path.relative_to(source).as_posix(), path.stat().st_size, path.stat().st_mtime_ns)
        for path in sorted(source.rglob("*"))
        if path.is_file()
    ]


def verify_diff() -> list[str]:
    failures: list[str] = []
    result = run_cli("diff", "0.114.0", "0.115.0")
    print("=" * 72)
    print("REAL DIFF 0.114.0 -> 0.115.0")
    lines = result.stdout.splitlines()
    print("\n".join(lines[:12]))
    print("EXIT", result.returncode)
    if result.returncode != 0:
        failures.append(f"diff 退出码为 {result.returncode}：{result.stderr.strip()}")
    expected_counts = (
        "源码：新增 45，删除 9，变化 287，未变化 3603",
        "本地化：新增键 203，删除键 211，值变化 737，未变化键 126075；比较表文件 783 个，忽略非 JSON 文件 132 个",
        "资源：新增 31，删除 3798，大小变化 272，未变化 13322",
    )
    for expected in expected_counts:
        if expected not in result.stdout:
            failures.append(f"真实差异计数不符合预期：{expected}")
    return failures


def verify_dependencies() -> list[str]:
    failures: list[str] = []
    mods = sorted(
        path
        for path in MOD_ROOT.iterdir()
        if path.is_dir() and path.name.startswith("STS2Mod-")
    )
    print("=" * 72)
    print(f"ACTIVE MODS: {len(mods)}")
    if len(mods) != 18:
        failures.append(f"活跃 mod 数量不是 18：{len(mods)}")
    ritsu_mods: set[str] = set()
    no_dependency_mods: set[str] = set()
    for mod in mods:
        before = state_of_9_src(mod)
        result = run_cli("deps", "check", "--root", str(mod))
        after = state_of_9_src(mod)
        print("-" * 72)
        print(f"MOD {mod.name} EXIT {result.returncode}")
        print(result.stdout, end="")
        if result.stderr:
            print("STDERR:", result.stderr, file=sys.stderr)
        if result.returncode != 0:
            failures.append(f"{mod.name}: deps check 退出码 {result.returncode}")
        if before != after:
            failures.append(f"{mod.name}: 9.SRC 文件状态发生变化")
        manifest_match = re.search(r"^清单：(\d+) 份$", result.stdout, re.MULTILINE)
        project_match = re.search(r"^工程：(\d+) 个$", result.stdout, re.MULTILINE)
        if not manifest_match or int(manifest_match.group(1)) < 1:
            failures.append(f"{mod.name}: 没有识别到清单")
        if not project_match or int(project_match.group(1)) < 1:
            failures.append(f"{mod.name}: 没有识别到工程")
        if "## STS2-RitsuLib" in result.stdout:
            ritsu_mods.add(mod.name)
            status_match = re.search(
                r"## STS2-RitsuLib\n状态：.*（(current|update_available|blocked|unknown)）",
                result.stdout,
            )
            if status_match is None or status_match.group(1) not in ("current", "update_available"):
                failures.append(f"{mod.name}: RitsuLib 状态不是可用结论")
            if "本机安装：\n  - " not in result.stdout:
                failures.append(f"{mod.name}: 没有列出本机安装版本")
            if "上游版本：" not in result.stdout or "GitHub" not in result.stdout:
                failures.append(f"{mod.name}: 没有列出上游版本和来源")
        elif "结论：未发现声明的第三方依赖或已登记的工程引用。" in result.stdout:
            no_dependency_mods.add(mod.name)
        else:
            failures.append(f"{mod.name}: 依赖输出无法分类")

    expected_ritsu = {
        "STS2Mod-达弗修改",
        "STS2Mod-回调头冠",
        "STS2Mod-角色mod屏蔽",
        "STS2Mod-优化棱彩宝石",
        "STS2Mod-Stats The Spire",
    }
    print("=" * 72)
    print("RITSU MODS:", len(ritsu_mods), "；NO DEPENDENCY MODS:", len(no_dependency_mods))
    if ritsu_mods != expected_ritsu:
        failures.append(
            f"声明 RitsuLib 的 mod 不符合实际调研：{sorted(ritsu_mods)}"
        )
    if len(no_dependency_mods) != 13:
        failures.append(f"无依赖 mod 数量不是 13：{len(no_dependency_mods)}")
    if not (REFERENCE_ROOT / "v0.115.0").is_dir():
        failures.append("真实参考根目录没有 v0.115.0")
    return failures


def main() -> int:
    failures = [*verify_diff(), *verify_dependencies()]
    print("=" * 72)
    if failures:
        print("FAIL")
        for item in failures:
            print(" -", item)
        return 1
    print("PASS：真实差异、18 个活跃 mod、只读状态全部通过。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
