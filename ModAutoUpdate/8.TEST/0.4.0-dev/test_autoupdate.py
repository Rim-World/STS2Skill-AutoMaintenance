#!/usr/bin/env python3
"""AutoUpdate 第一版参考快照工具的单元与集成测试。"""

from __future__ import annotations

import hashlib
import json
import os
import struct
import subprocess
import sys
import unittest
from datetime import datetime
from pathlib import Path


HERE = Path(__file__).resolve().parent
AUTOUPDATE_DIR = HERE.parents[1]
MOD_ROOT = AUTOUPDATE_DIR.parent.parent
TOOL = AUTOUPDATE_DIR / "9.SRC" / "mod-auto-update" / "scripts" / "autoupdate.py"
REAL_REFERENCE = MOD_ROOT / "STS2-Reference" / "01-References" / "STS2"
ILSPY = Path.home() / ".dotnet" / "tools" / "ilspycmd.exe"
WORK = HERE / "work" / f"test-work-{datetime.now():%Y%m%d-%H%M%S-%f}"

sys.dont_write_bytecode = True
sys.path.insert(0, str(TOOL.parent))
from autoupdate_lib.pck import PckError, extract_reference_files  # noqa: E402


def build_pck(files: dict[str, bytes]) -> bytes:
    """构造一个足够测试用的 Godot PCK v3 文件。"""

    header_size = 40
    file_base = 1024
    payload = bytearray()
    entries: list[tuple[str, int, int]] = []
    for name, value in files.items():
        offset = len(payload)
        payload.extend(value)
        entries.append((name, offset, len(value)))
    directory = bytearray(struct.pack("<I", len(entries)))
    for name, offset, size in entries:
        raw_name = name.encode("utf-8")
        directory.extend(struct.pack("<I", len(raw_name)))
        directory.extend(raw_name)
        directory.extend(struct.pack("<QQ", offset, size))
        directory.extend(b"\x00" * 16)
        directory.extend(struct.pack("<I", 0))
    dir_offset = file_base + len(payload)
    header = (
        b"GDPC"
        + struct.pack("<I", 3)
        + struct.pack("<III", 4, 5, 1)
        + struct.pack("<I", 2)
        + struct.pack("<QQ", file_base, dir_offset)
    )
    assert len(header) == header_size
    return bytes(header) + b"\x00" * (file_base - header_size) + bytes(payload) + bytes(directory)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def make_source(
    directory: Path,
    version: str,
    pck: bytes,
    dll: bytes = b"not a real managed assembly",
    xml: bytes | None = None,
) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "release_info.json").write_text(
        json.dumps({"version": version, "commit": "testcommit"}, ensure_ascii=False),
        encoding="utf-8",
    )
    (directory / "SlayTheSpire2.pck").write_bytes(pck)
    data_dir = directory / "data_sts2_windows_x86_64"
    data_dir.mkdir()
    (data_dir / "sts2.dll").write_bytes(dll)
    if xml is not None:
        (data_dir / "sts2.xml").write_bytes(xml)
    return directory


class AutoUpdateSnapshotTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        WORK.mkdir(parents=True, exist_ok=True)
        print(f"测试工作目录：{WORK}")

    def setUp(self) -> None:
        self.case = WORK / self._testMethodName
        self.case.mkdir(parents=True, exist_ok=True)

    # 测试辅助 -----------------------------------------------------------------

    def write_config(
        self,
        snapshot_root: Path,
        game_dirs: list[Path] | None = None,
        ilspycmd: str | Path | None = None,
        name: str = "config.json",
    ) -> Path:
        snapshot_root.mkdir(parents=True, exist_ok=True)
        config = {
            "snapshot_root": str(snapshot_root),
            "game_dirs": [str(item) for item in (game_dirs or [])],
            "ilspycmd": str(ilspycmd or ILSPY),
        }
        path = self.case / name
        path.write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")
        return path

    def run_cli(
        self,
        *args: str,
        config: Path | None = None,
        env_extra: dict[str, str] | None = None,
    ) -> subprocess.CompletedProcess[str]:
        command = [sys.executable, "-B", str(TOOL)]
        if config is not None:
            command += ["--config", str(config)]
        command += list(args)
        env = os.environ.copy()
        env.pop("MOD_AUTO_UPDATE_CONFIG", None)
        if env_extra:
            env.update(env_extra)
        return subprocess.run(
            command,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=env,
            cwd=str(AUTOUPDATE_DIR),
            check=False,
        )

    def make_complete_snapshot(
        self, directory: Path, version: str, *, with_xml: bool = True, with_manifest: bool = False
    ) -> None:
        directory.mkdir(parents=True)
        (directory / "README.md").write_text(f"# 测试快照 v{version}\n", encoding="utf-8")
        assemblies = directory / "assemblies"
        assemblies.mkdir()
        (assemblies / "sts2.dll").write_bytes(b"test-dll")
        if with_xml:
            (assemblies / "sts2.xml").write_bytes(b"test-xml")
        decompiled = directory / "decompiled"
        decompiled.mkdir()
        (decompiled / "Sample.cs").write_text("class Sample {}\n", encoding="utf-8")
        localization = directory / "localization" / "eng"
        localization.mkdir(parents=True)
        cards = localization / "cards.json"
        cards.write_text('{"CARD.title":"Card"}', encoding="utf-8")
        (directory / "filelist.txt").write_text(
            f"localization/eng/cards.json\t{cards.stat().st_size}\n", encoding="utf-8"
        )
        if with_manifest:
            manifest = {
                "schema_version": 1,
                "game_version": version,
                "status": "complete",
                "created_at": "2026-12-24T00:00:00+08:00",
                "source": {},
                "tools": {},
                "counts": {
                    "pck_entries": 1,
                    "decompiled_cs": 1,
                    "localization_files": 1,
                    "localization_languages": 1,
                    "card_index_keys": 0,
                },
                "artifacts": {
                    "assemblies/sts2.dll": {
                        "bytes": (assemblies / "sts2.dll").stat().st_size,
                        "sha256": sha256(assemblies / "sts2.dll"),
                    },
                    "filelist.txt": {
                        "bytes": (directory / "filelist.txt").stat().st_size,
                        "sha256": sha256(directory / "filelist.txt"),
                    },
                    "README.md": {
                        "bytes": (directory / "README.md").stat().st_size,
                        "sha256": sha256(directory / "README.md"),
                    },
                },
            }
            if with_xml:
                manifest["artifacts"]["assemblies/sts2.xml"] = {
                    "bytes": (assemblies / "sts2.xml").stat().st_size,
                    "sha256": sha256(assemblies / "sts2.xml"),
                }
            (directory / "snapshot.json").write_text(
                json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
            )

    def snapshot_state(self, root: Path) -> list[tuple[str, int, int]]:
        return [
            (path.relative_to(root).as_posix(), path.stat().st_size, path.stat().st_mtime_ns)
            for path in sorted(root.rglob("*"))
            if path.is_file()
        ]

    # 用例 ---------------------------------------------------------------------

    def test_01_help_and_version(self) -> None:
        help_result = self.run_cli("--help")
        self.assertEqual(help_result.returncode, 0, help_result.stderr)
        self.assertIn("snapshot", help_result.stdout)
        version_result = self.run_cli("--version")
        self.assertEqual(version_result.returncode, 0, version_result.stderr)
        self.assertIn("0.4.0-dev", version_result.stdout)

    def test_02_config_missing(self) -> None:
        missing = self.case / "missing-config.json"
        result = self.run_cli("snapshot", "check", "0.115.0", config=missing)
        self.assertEqual(result.returncode, 2)
        self.assertIn("找不到配置文件", result.stderr)
        self.assertFalse(missing.exists())

    def test_03_config_bad_field(self) -> None:
        root = self.case / "reference"
        root.mkdir()
        bad_missing = self.case / "missing-ilspycmd.json"
        bad_missing.write_text(
            json.dumps({"snapshot_root": str(root), "game_dirs": []}), encoding="utf-8"
        )
        result = self.run_cli("snapshot", "check", "0.115.0", config=bad_missing)
        self.assertEqual(result.returncode, 2)
        self.assertIn("ilspycmd", result.stderr)
        bad_type = self.case / "bad-game-dirs.json"
        bad_type.write_text(
            json.dumps(
                {"snapshot_root": str(root), "game_dirs": "nope", "ilspycmd": str(ILSPY)}
            ),
            encoding="utf-8",
        )
        result = self.run_cli("snapshot", "check", "0.115.0", config=bad_type)
        self.assertEqual(result.returncode, 2)
        self.assertIn("game_dirs", result.stderr)

    def test_04_version_normalization_and_invalid(self) -> None:
        root = self.case / "reference"
        self.make_complete_snapshot(root / "v0.200.0", "0.200.0")
        config = self.write_config(root)
        for value in ("0.200.0", "v0.200.0", "V0.200.0"):
            with self.subTest(value=value):
                result = self.run_cli("snapshot", "check", value, config=config)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertIn("complete", result.stdout)
        for value in ("../0.200.0", r"..\0.200.0", "0.200", "not-a-version", "0.200.0/../../x"):
            with self.subTest(value=value):
                result = self.run_cli("snapshot", "check", value, config=config)
                self.assertEqual(result.returncode, 2)
                self.assertIn("版本号格式不合法", result.stderr)

    @unittest.skipUnless(REAL_REFERENCE.is_dir(), "本机没有真实参考库")
    def test_05_real_snapshots(self) -> None:
        config = self.write_config(REAL_REFERENCE)
        for version in ("0.111.1", "0.113.1", "0.114.0", "0.115.0"):
            with self.subTest(version=version, expected="complete"):
                result = self.run_cli("snapshot", "check", version, config=config)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertIn("结论：完整（complete）", result.stdout)
        for version in ("0.107.1", "0.111.0", "0.113.0"):
            with self.subTest(version=version, expected="partial"):
                result = self.run_cli("snapshot", "check", version, config=config)
                self.assertEqual(result.returncode, 4)
                self.assertIn("结论：部分（partial）", result.stdout)
                self.assertIn("缺少非空的 assemblies/sts2.dll", result.stdout)
        missing = self.run_cli("snapshot", "check", "0.999.999", config=config)
        self.assertEqual(missing.returncode, 4)
        self.assertIn("结论：缺失（missing）", missing.stdout)

    def test_06_xml_requirement_by_version(self) -> None:
        root = self.case / "reference"
        self.make_complete_snapshot(root / "v0.115.0", "0.115.0", with_xml=False)
        self.make_complete_snapshot(root / "v0.114.0", "0.114.0", with_xml=False)
        config = self.write_config(root)
        new_result = self.run_cli("snapshot", "check", "0.115.0", config=config)
        self.assertEqual(new_result.returncode, 4)
        self.assertIn("缺少 assemblies/sts2.xml", new_result.stdout)
        old_result = self.run_cli("snapshot", "check", "0.114.0", config=config)
        self.assertEqual(old_result.returncode, 0, old_result.stdout + old_result.stderr)

    def test_07_manifest_counts_and_hash(self) -> None:
        root = self.case / "reference"
        directory = root / "v0.115.0"
        self.make_complete_snapshot(directory, "0.115.0", with_manifest=True)
        config = self.write_config(root)
        good = self.run_cli("snapshot", "check", "0.115.0", config=config)
        self.assertEqual(good.returncode, 0, good.stdout + good.stderr)
        manifest_path = directory / "snapshot.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest["counts"]["decompiled_cs"] = 2
        manifest_path.write_text(json.dumps(manifest, ensure_ascii=False), encoding="utf-8")
        bad_count = self.run_cli("snapshot", "check", "0.115.0", config=config)
        self.assertEqual(bad_count.returncode, 4)
        self.assertIn("counts.decompiled_cs", bad_count.stdout)
        manifest["counts"]["decompiled_cs"] = 1
        manifest["artifacts"]["assemblies/sts2.dll"]["sha256"] = "0" * 64
        manifest_path.write_text(json.dumps(manifest, ensure_ascii=False), encoding="utf-8")
        bad_hash = self.run_cli("snapshot", "check", "0.115.0", config=config)
        self.assertEqual(bad_hash.returncode, 4)
        self.assertIn("SHA-256", bad_hash.stdout)

    def test_08_create_existing_complete_is_not_modified(self) -> None:
        root = self.case / "reference"
        self.make_complete_snapshot(root / "v0.115.0", "0.115.0")
        config = self.write_config(root)
        before = self.snapshot_state(root)
        result = self.run_cli("snapshot", "create", "0.115.0", config=config)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("未修改任何文件", result.stdout)
        self.assertEqual(before, self.snapshot_state(root))

    def test_09_create_existing_partial_is_blocked(self) -> None:
        root = self.case / "reference"
        partial = root / "v0.115.0"
        partial.mkdir(parents=True)
        (partial / "README.md").write_text("# 不完整 v0.115.0\n", encoding="utf-8")
        config = self.write_config(root)
        before = self.snapshot_state(root)
        result = self.run_cli("snapshot", "create", "0.115.0", config=config)
        self.assertEqual(result.returncode, 3)
        self.assertIn("不会覆盖", result.stderr)
        self.assertEqual(before, self.snapshot_state(root))
        self.assertFalse((root / ".staging").exists())

    def test_10_source_missing_or_version_mismatch(self) -> None:
        root = self.case / "reference"
        source = make_source(self.case / "source-0.114.0", "v0.114.0", b"junk")
        config = self.write_config(root, [source])
        missing = self.run_cli("snapshot", "create", "0.115.0", config=config)
        self.assertEqual(missing.returncode, 3)
        self.assertIn("没有找到版本为 0.115.0", missing.stderr)
        self.assertIn("版本为 0.114.0", missing.stderr)
        self.assertFalse((root / ".staging").exists())
        explicit = self.run_cli(
            "snapshot", "create", "0.115.0", "--source-dir", str(source), config=config
        )
        self.assertEqual(explicit.returncode, 3)
        self.assertIn("版本与请求不一致", explicit.stderr)
        self.assertFalse((root / ".staging").exists())

    def test_11_source_missing_xml_blocked(self) -> None:
        root = self.case / "reference"
        source = make_source(self.case / "source-0.115.0", "v0.115.0", b"junk")
        config = self.write_config(root, [source])
        result = self.run_cli("snapshot", "create", "0.115.0", config=config)
        self.assertEqual(result.returncode, 3)
        self.assertIn("缺少非空的 sts2.xml", result.stderr)
        self.assertFalse((root / ".staging").exists())

    @unittest.skipUnless(ILSPY.is_file(), "本机没有 ilspycmd")
    def test_12_corrupt_pck_keeps_staging_without_final(self) -> None:
        root = self.case / "reference"
        source = make_source(self.case / "source-0.1.0", "v0.1.0", b"not a Godot PCK")
        config = self.write_config(root, [source])
        result = self.run_cli("snapshot", "create", "0.1.0", config=config)
        self.assertEqual(result.returncode, 4, result.stdout + result.stderr)
        self.assertIn("PCK 提取失败", result.stderr)
        self.assertFalse((root / "v0.1.0").exists())
        staging_dirs = list((root / ".staging").iterdir())
        self.assertEqual(len(staging_dirs), 1)
        self.assertFalse((staging_dirs[0] / "snapshot.json").exists())

    @unittest.skipUnless(ILSPY.is_file(), "本机没有 ilspycmd")
    def test_13_ilspy_failure_keeps_staging_without_final(self) -> None:
        root = self.case / "reference"
        files = {
            "localization/eng/cards.json": b'{"CARD.title":"Card"}',
            "localization/zhs/cards.json": b'{"CARD.title":"Card"}',
        }
        source = make_source(self.case / "source-0.1.0", "v0.1.0", build_pck(files))
        config = self.write_config(root, [source])
        result = self.run_cli("snapshot", "create", "0.1.0", config=config)
        self.assertEqual(result.returncode, 4, result.stdout + result.stderr)
        self.assertIn("生成失败", result.stderr)
        self.assertFalse((root / "v0.1.0").exists())
        staging_dirs = list((root / ".staging").iterdir())
        self.assertEqual(len(staging_dirs), 1)
        self.assertFalse((staging_dirs[0] / "snapshot.json").exists())
        self.assertTrue((staging_dirs[0] / "logs").is_dir())

    def test_14_env_config(self) -> None:
        root = self.case / "reference"
        self.make_complete_snapshot(root / "v0.200.0", "0.200.0")
        config = self.write_config(root, name="env-config.json")
        result = self.run_cli(
            "snapshot",
            "check",
            "0.200.0",
            env_extra={"MOD_AUTO_UPDATE_CONFIG": str(config)},
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_15_default_config_location(self) -> None:
        fake_home = self.case / "home"
        root = self.case / "reference"
        self.make_complete_snapshot(root / "v0.200.0", "0.200.0")
        config = self.write_config(root, name="default-config.json")
        default_path = fake_home / ".mod-auto-update" / "config.json"
        default_path.parent.mkdir(parents=True)
        default_path.write_text(config.read_text(encoding="utf-8"), encoding="utf-8")
        result = self.run_cli(
            "snapshot",
            "check",
            "0.200.0",
            env_extra={"USERPROFILE": str(fake_home), "HOME": str(fake_home)},
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_16_pck_extraction_is_localization_only(self) -> None:
        files = {
            "localization/eng/cards.json": b'{"CARD.title":"Card","CARD.description":"Desc"}',
            "localization/zhs/cards.json": b'{"CARD.title":"card-zh","CARD.description":"desc-zh"}',
            "localization/eng/patch_notes/note.md": b"hello",
            "images/icon.png": b"not an image",
            "src/Placeholder.cs": b"",
        }
        pck_path = self.case / "fixture.pck"
        pck_path.write_bytes(build_pck(files))
        out_dir = self.case / "out"
        out_dir.mkdir()
        extraction = extract_reference_files(pck_path, out_dir)
        self.assertEqual(extraction.pck_entries, 5)
        self.assertEqual(extraction.localization_files, 3)
        self.assertEqual(extraction.localization_languages, 2)
        self.assertEqual(extraction.card_index_keys, 1)
        self.assertFalse((out_dir / "src").exists())
        self.assertFalse((out_dir / "images").exists())
        relative = sorted(p.relative_to(out_dir).as_posix() for p in out_dir.rglob("*") if p.is_file())
        self.assertEqual(
            relative,
            [
                "card-index-eng-zhs.json",
                "filelist.txt",
                "localization/eng/cards.json",
                "localization/eng/patch_notes/note.md",
                "localization/zhs/cards.json",
            ],
        )
        lines = (out_dir / "filelist.txt").read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(lines), 5)
        self.assertIn("src/Placeholder.cs\t0", lines)

    def test_17_pck_rejects_path_traversal(self) -> None:
        files = {"localization/../evil.txt": b"evil"}
        pck_path = self.case / "evil.pck"
        pck_path.write_bytes(build_pck(files))
        out_dir = self.case / "out"
        out_dir.mkdir()
        with self.assertRaises(PckError):
            extract_reference_files(pck_path, out_dir)
        self.assertFalse((self.case / "evil.txt").exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
