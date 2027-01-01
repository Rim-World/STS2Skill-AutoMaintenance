"""发布包打包与核对测试。"""

from __future__ import annotations

import hashlib
import stat
import tempfile
import unittest
import warnings
import zipfile
from pathlib import Path

from support import combined_output, run_cli, write_text


class ReleasePackageTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="mod-release-zip-")
        self.root = Path(self._tmp.name)
        self.mod = self.root / "installed" / "PrismaticGemFilter"
        write_text(self.mod / "mod_manifest.json", '{"id":"PrismaticGemFilter"}\n')
        (self.mod / "PrismaticGemFilter.dll").write_bytes(b"MZ-fake-dll\x00\x01")
        (self.mod / "PrismaticGemFilter.pck").write_bytes(b"GDPC-fake-pck" * 3)
        write_text(self.mod / "docs" / "note.txt", "nested file\n")
        # 上传器工作目录不属于运行文件。
        write_text(self.mod / ".sts2-workshop-uploader" / "state.workshop", "local upload state\n")
        write_text(self.mod / ".sts2-workshop-uploader" / "localized" / "schinese" / "description.md", "本地文案\n")
        self.zip_out = self.root / "out" / "PrismaticGemFilter-0.1.0.zip"
        self.zip_out.parent.mkdir(parents=True)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def package(self):
        return run_cli(
            "release", "package",
            "--installed-mod", str(self.mod),
            "--output", str(self.zip_out),
            temp_dir=self.root,
        )

    def check(self, zip_path: Path | None = None):
        return run_cli(
            "release", "check",
            "--zip-file", str(zip_path or self.zip_out),
            "--installed-mod", str(self.mod),
            temp_dir=self.root,
        )

    def make_zip(self, entries: list[tuple[str, bytes]], extra_infos: list[zipfile.ZipInfo] | None = None) -> Path:
        path = self.root / f"custom-{len(list(self.root.glob('custom-*.zip')))}.zip"
        with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for name, data in entries:
                zf.writestr(name, data)
            for info in extra_infos or []:
                zf.writestr(info, b"data")
        return path

    def base_entries(self) -> list[tuple[str, bytes]]:
        return [
            ("PrismaticGemFilter/mod_manifest.json", b'{"id":"PrismaticGemFilter"}\n'),
            ("PrismaticGemFilter/PrismaticGemFilter.dll", b"MZ-fake-dll\x00\x01"),
            ("PrismaticGemFilter/PrismaticGemFilter.pck", b"GDPC-fake-pck" * 3),
            ("PrismaticGemFilter/docs/note.txt", b"nested file\n"),
        ]

    def test_package_builds_correct_layout_and_excludes_uploader(self) -> None:
        result = self.package()
        self.assertEqual(result.returncode, 0, combined_output(result))
        self.assertTrue(self.zip_out.exists())
        with zipfile.ZipFile(self.zip_out) as zf:
            names = zf.namelist()
            self.assertEqual(names, sorted(names))
            self.assertTrue(all(n.startswith("PrismaticGemFilter/") for n in names))
            self.assertEqual(len(names), 4)
            self.assertFalse(any(".sts2-workshop-uploader" in n for n in names))
            self.assertEqual(zf.read("PrismaticGemFilter/PrismaticGemFilter.dll"), b"MZ-fake-dll\x00\x01")
            self.assertEqual(
                zf.read("PrismaticGemFilter/PrismaticGemFilter.pck"),
                b"GDPC-fake-pck" * 3,
            )

    def test_packaged_zip_passes_check(self) -> None:
        self.assertEqual(self.package().returncode, 0)
        result = self.check()
        self.assertEqual(result.returncode, 0, combined_output(result))
        self.assertIn("PrismaticGemFilter", combined_output(result))
        self.assertIn("4", combined_output(result))

    def test_package_refuses_existing_output(self) -> None:
        self.assertEqual(self.package().returncode, 0)
        before = hashlib.sha256(self.zip_out.read_bytes()).hexdigest()
        result = self.package()
        self.assertEqual(result.returncode, 2, combined_output(result))
        self.assertEqual(hashlib.sha256(self.zip_out.read_bytes()).hexdigest(), before)
        self.assertIn("已存在", combined_output(result))

    def test_package_excludes_pdb_debug_symbols(self) -> None:
        (self.mod / "PrismaticGemFilter.pdb").write_bytes(b"fake pdb")
        (self.mod / "symbols").mkdir()
        (self.mod / "symbols" / "UPPER.PDB").write_bytes(b"fake uppercase pdb")
        result = self.package()
        self.assertEqual(result.returncode, 0, combined_output(result))
        self.assertIn("已排除 .pdb：2 个", combined_output(result))
        with zipfile.ZipFile(self.zip_out) as zf:
            names = zf.namelist()
        self.assertFalse(any(name.lower().endswith(".pdb") for name in names), names)
        self.assertEqual(len(names), 4)
        checked = self.check()
        self.assertEqual(checked.returncode, 0, combined_output(checked))

    def test_zip_with_pdb_member_is_rejected(self) -> None:
        entries = self.base_entries() + [
            ("PrismaticGemFilter/PrismaticGemFilter.pdb", b"fake pdb"),
        ]
        result = self.check(self.make_zip(entries))
        self.assertEqual(result.returncode, 1, combined_output(result))
        self.assertIn("多余", combined_output(result))
        self.assertIn("PrismaticGemFilter.pdb", combined_output(result))
        self.assertIn(".pdb", combined_output(result))

    def test_flat_zip_fails(self) -> None:
        path = self.make_zip([("PrismaticGemFilter.dll", b"MZ-fake-dll\x00\x01")])
        result = self.check(path)
        self.assertEqual(result.returncode, 1, combined_output(result))
        self.assertIn("顶层", combined_output(result))

    def test_wrong_top_level_name_fails(self) -> None:
        entries = [(n.replace("PrismaticGemFilter/", "WrongFolder/", 1), d) for n, d in self.base_entries()]
        result = self.check(self.make_zip(entries))
        self.assertEqual(result.returncode, 1, combined_output(result))
        self.assertIn("PrismaticGemFilter", combined_output(result))

    def test_extra_top_level_file_fails(self) -> None:
        entries = self.base_entries() + [("other.txt", b"extra")]
        result = self.check(self.make_zip(entries))
        self.assertEqual(result.returncode, 1, combined_output(result))
        self.assertIn("other.txt", combined_output(result))

    def test_missing_file_fails(self) -> None:
        entries = [e for e in self.base_entries() if not e[0].endswith("note.txt")]
        result = self.check(self.make_zip(entries))
        self.assertEqual(result.returncode, 1, combined_output(result))
        self.assertIn("缺少", combined_output(result))
        self.assertIn("docs/note.txt", combined_output(result))

    def test_extra_nested_file_fails(self) -> None:
        entries = self.base_entries() + [("PrismaticGemFilter/extra.txt", b"extra")]
        result = self.check(self.make_zip(entries))
        self.assertEqual(result.returncode, 1, combined_output(result))
        self.assertIn("多余", combined_output(result))
        self.assertIn("extra.txt", combined_output(result))

    def test_changed_content_fails(self) -> None:
        entries = [
            (name, b"changed" if name.endswith(".pck") else data)
            for name, data in self.base_entries()
        ]
        result = self.check(self.make_zip(entries))
        self.assertEqual(result.returncode, 1, combined_output(result))
        self.assertIn("内容不一致", combined_output(result))
        self.assertIn("PrismaticGemFilter.pck", combined_output(result))

    def test_uploader_directory_in_zip_is_extra(self) -> None:
        entries = self.base_entries() + [("PrismaticGemFilter/.sts2-workshop-uploader/state.workshop", b"x")]
        result = self.check(self.make_zip(entries))
        self.assertEqual(result.returncode, 1, combined_output(result))
        self.assertIn(".sts2-workshop-uploader", combined_output(result))

    def test_parent_traversal_path_fails(self) -> None:
        entries = self.base_entries() + [("PrismaticGemFilter/../evil.txt", b"evil")]
        result = self.check(self.make_zip(entries))
        self.assertEqual(result.returncode, 1, combined_output(result))
        self.assertIn("..", combined_output(result))

    def test_backslash_path_fails(self) -> None:
        path = self.root / "backslash.zip"
        info = zipfile.ZipInfo("placeholder")
        info.filename = "PrismaticGemFilter\\PrismaticGemFilter.dll"
        with zipfile.ZipFile(path, "w") as zf:
            zf.writestr(info, b"MZ-fake-dll\x00\x01")
        result = self.check(path)
        self.assertEqual(result.returncode, 1, combined_output(result))
        self.assertIn("反斜杠", combined_output(result))

    def test_symlink_entry_fails(self) -> None:
        info = zipfile.ZipInfo("PrismaticGemFilter/link")
        info.create_system = 3
        info.external_attr = (stat.S_IFLNK | 0o777) << 16
        path = self.make_zip(self.base_entries(), [info])
        result = self.check(path)
        self.assertEqual(result.returncode, 1, combined_output(result))
        self.assertIn("符号链接", combined_output(result))

    def test_duplicate_entry_fails(self) -> None:
        path = self.root / "duplicate.zip"
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            with zipfile.ZipFile(path, "w") as zf:
                for name, data in self.base_entries():
                    zf.writestr(name, data)
                zf.writestr("PrismaticGemFilter/PrismaticGemFilter.dll", b"dup")
        result = self.check(path)
        self.assertEqual(result.returncode, 1, combined_output(result))
        self.assertIn("重复", combined_output(result))

    def test_empty_zip_fails(self) -> None:
        path = self.root / "empty.zip"
        with zipfile.ZipFile(path, "w"):
            pass
        result = self.check(path)
        self.assertEqual(result.returncode, 1, combined_output(result))
        self.assertIn("空", combined_output(result))

    def test_directory_entry_inside_top_folder_is_allowed(self) -> None:
        path = self.root / "with-dir-entry.zip"
        with zipfile.ZipFile(path, "w") as zf:
            zf.writestr("PrismaticGemFilter/", b"")
            for name, data in self.base_entries():
                zf.writestr(name, data)
        result = self.check(path)
        self.assertEqual(result.returncode, 0, combined_output(result))

    def test_encrypted_entry_rejected_without_password(self) -> None:
        # 在真实 zip 的本地文件头和中央目录头设置加密标志位，测试规则本身。
        base = self.make_zip(self.base_entries())
        raw = bytearray(base.read_bytes())
        for signature, offset in ((b"PK\x03\x04", 6), (b"PK\x01\x02", 8)):
            start = 0
            while True:
                index = raw.find(signature, start)
                if index < 0:
                    break
                raw[index + offset] |= 0x01
                start = index + 4
        path = self.root / "encrypted.zip"
        path.write_bytes(bytes(raw))
        result = self.check(path)
        self.assertEqual(result.returncode, 1, combined_output(result))
        self.assertIn("加密", combined_output(result))

    def test_missing_installed_mod_directory_is_error(self) -> None:
        result = run_cli(
            "release", "check",
            "--zip-file", str(self.zip_out),
            "--installed-mod", str(self.root / "missing"),
            temp_dir=self.root,
        )
        self.assertEqual(result.returncode, 2, combined_output(result))


class AssetSelectionTests(unittest.TestCase):
    def test_runtime_asset_skips_source_zip(self) -> None:
        from release_assets_helper import select_runtime_asset

        assets = [
            {"name": "ModName.v1.0.zip", "size": 10},
            {"name": "ModNameSourceCode.zip", "size": 20},
        ]
        self.assertEqual(select_runtime_asset(assets)["name"], "ModName.v1.0.zip")

    def test_multiple_runtime_assets_require_explicit_choice(self) -> None:
        from release_assets_helper import select_runtime_asset

        assets = [{"name": "A-1.zip"}, {"name": "B-2.zip"}]
        with self.assertRaises(Exception) as ctx:
            select_runtime_asset(assets)
        self.assertIn("--asset", str(ctx.exception))

    def test_no_runtime_asset_is_error(self) -> None:
        from release_assets_helper import select_runtime_asset

        assets = [{"name": "ModSource.zip"}]
        with self.assertRaises(Exception) as ctx:
            select_runtime_asset(assets)
        self.assertIn("压缩包", str(ctx.exception))

    def test_explicit_asset_selected_exactly(self) -> None:
        from release_assets_helper import select_runtime_asset

        assets = [{"name": "A-1.zip"}, {"name": "B-2.zip"}]
        self.assertEqual(select_runtime_asset(assets, "B-2.zip")["name"], "B-2.zip")

    def test_missing_explicit_asset_is_error(self) -> None:
        from release_assets_helper import select_runtime_asset

        with self.assertRaises(Exception):
            select_runtime_asset([{"name": "A-1.zip"}], "missing.zip")


if __name__ == "__main__":
    unittest.main()
