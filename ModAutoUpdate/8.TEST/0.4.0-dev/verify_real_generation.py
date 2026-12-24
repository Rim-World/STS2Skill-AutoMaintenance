#!/usr/bin/env python3
"""比较临时根目录中刚生成的 0.115.0 快照与现有参考快照。"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def rel_hashes(directory: Path, pattern: str) -> dict[str, str]:
    return {
        path.relative_to(directory).as_posix(): digest(path)
        for path in sorted(directory.rglob(pattern))
        if path.is_file()
    }


def main() -> int:
    if len(sys.argv) != 3:
        print("用法：verify_real_generation.py <生成的snapshot_root> <现有snapshot_root>")
        return 2
    generated_root = Path(sys.argv[1])
    reference_root = Path(sys.argv[2])
    generated = generated_root / "v0.115.0"
    reference = reference_root / "v0.115.0"
    failures: list[str] = []

    manifest = json.loads((generated / "snapshot.json").read_text(encoding="utf-8"))
    print(f"生成快照：{generated}")
    print(f"对照快照：{reference}")
    print(f"清单计数：{json.dumps(manifest['counts'], ensure_ascii=False, sort_keys=True)}")
    expected_counts = {
        "pck_entries": 13625,
        "decompiled_cs": 3935,
        "localization_files": 915,
        "localization_languages": 17,
        "card_index_keys": 746,
    }
    for key, expected in expected_counts.items():
        actual = manifest["counts"].get(key)
        print(f"{key}: {actual}（期望 {expected}）")
        if actual != expected:
            failures.append(f"计数不符：{key}={actual}，期望 {expected}")
    print(f"ilspycmd 版本：{manifest['tools'].get('ilspycmd')}")
    print(f"XML 已保留：{(generated / 'assemblies' / 'sts2.xml').is_file()}")

    print("\n程序集哈希比较：")
    for name in ("sts2.dll", "sts2.xml"):
        left = generated / "assemblies" / name
        right = reference / "assemblies" / name
        left_hash = digest(left) if left.is_file() else None
        right_hash = digest(right) if right.is_file() else None
        print(f"  {name}: {'一致' if left_hash == right_hash else '不一致'}")
        if left_hash != right_hash:
            failures.append(f"程序集哈希不一致：{name}")

    print("\n本地化文件比较（相对路径 + SHA-256）：")
    generated_loc = rel_hashes(generated / "localization", "*")
    reference_loc = rel_hashes(reference / "localization", "*")
    print(f"  生成 {len(generated_loc)} 个，现有 {len(reference_loc)} 个")
    print(f"  路径和哈希一致：{generated_loc == reference_loc}")
    if generated_loc != reference_loc:
        missing = sorted(set(reference_loc) - set(generated_loc))[:5]
        extra = sorted(set(generated_loc) - set(reference_loc))[:5]
        different = sorted(
            key for key in set(generated_loc) & set(reference_loc)
            if generated_loc[key] != reference_loc[key]
        )[:5]
        print(f"  缺少：{missing}；多出：{extra}；不同：{different}")
        failures.append("本地化文件与现有快照不一致")

    print("\n反编译 .cs 比较（相对路径 + SHA-256）：")
    generated_cs = rel_hashes(generated / "decompiled", "*.cs")
    reference_cs = rel_hashes(reference / "decompiled", "*.cs")
    print(f"  生成 {len(generated_cs)} 个，现有 {len(reference_cs)} 个")
    print(f"  文件集合一致：{set(generated_cs) == set(reference_cs)}")
    print(f"  路径和哈希一致：{generated_cs == reference_cs}")
    if generated_cs != reference_cs:
        different = sorted(
            key for key in set(generated_cs) & set(reference_cs)
            if generated_cs[key] != reference_cs[key]
        )
        print(f"  不同文件数：{len(different)}；示例：{different[:5]}")

    generated_list = (generated / "filelist.txt").read_text(encoding="utf-8").splitlines()
    reference_list = (reference / "filelist.txt").read_text(encoding="utf-8").splitlines()
    print("\nPCK 文件清单比较（忽略换行符差异）：")
    print(f"  生成 {len(generated_list)} 行，现有 {len(reference_list)} 行")
    print(f"  内容一致：{generated_list == reference_list}")
    if generated_list != reference_list:
        failures.append("PCK 文件清单与现有快照不一致")

    if failures:
        print("\n失败：")
        for failure in failures:
            print(f"  - {failure}")
        return 1
    print("\n验证通过：生成快照的核心计数与现有 v0.115.0 快照一致。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
