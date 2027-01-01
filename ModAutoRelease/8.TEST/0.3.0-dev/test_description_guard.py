"""description 字节护栏的失败方式与验收测试。"""

from __future__ import annotations

import hashlib
import tempfile
import unittest
from pathlib import Path

from support import combined_output, run_cli, write_text


class DescriptionGuardTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="mod-release-desc-")
        self.root = Path(self._tmp.name)
        self.mod = self.root / "ExampleMod"
        self.desc = self.mod / "description"
        self.zh = self.desc / "示例_中文.md"
        self.en = self.desc / "示例_英文.md"
        self.note = self.desc / "说明.txt"
        write_text(self.zh, "本 mod 支持 default 0.111.1 与 public beta 0.114.0。\n")
        write_text(self.en, "This mod supports Default 0.111.1 and Public Beta 0.114.0.\n")
        write_text(self.note, "other\n")
        self.state = self.root / "state" / "snapshot.json"

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def snapshot(self) -> None:
        result = run_cli(
            "description", "snapshot",
            "--mod-root", str(self.mod),
            "--state", str(self.state),
            temp_dir=self.root,
        )
        self.assertEqual(result.returncode, 0, combined_output(result))

    def check(self):
        return run_cli(
            "description", "check",
            "--mod-root", str(self.mod),
            "--state", str(self.state),
            temp_dir=self.root,
        )

    def test_unchanged_description_passes(self) -> None:
        self.snapshot()
        result = self.check()
        self.assertEqual(result.returncode, 0, combined_output(result))
        self.assertIn("通过", combined_output(result))

    def test_version_digit_replacement_passes(self) -> None:
        self.snapshot()
        write_text(self.zh, "本 mod 支持 default 0.111.1 与 public beta 0.115.0。\n")
        result = self.check()
        self.assertEqual(result.returncode, 0, combined_output(result))
        self.assertIn("改动 1 字节", combined_output(result))

    def test_each_file_has_independent_limit(self) -> None:
        self.snapshot()
        twenty = "0" * 20
        new_twenty = "1" * 20
        write_text(self.zh, f"版本 {twenty}\n")
        write_text(self.en, f"Version {twenty}\n")
        self.snapshot()
        write_text(self.zh, f"版本 {new_twenty}\n")
        write_text(self.en, f"Version {new_twenty}\n")
        result = self.check()
        self.assertEqual(result.returncode, 0, combined_output(result))
        self.assertIn("改动 20 字节", combined_output(result))

    def test_twenty_one_changed_digits_fail(self) -> None:
        self.snapshot()
        write_text(self.zh, "版本 111111111111111111111\n")
        self.snapshot()
        write_text(self.zh, "版本 222222222222222222222\n")
        result = self.check()
        self.assertEqual(result.returncode, 1, combined_output(result))
        text = combined_output(result)
        self.assertIn("21 字节", text)
        self.assertIn("20 字节", text)

    def test_non_digit_change_fails(self) -> None:
        self.snapshot()
        write_text(self.zh, "本 mod 支持 default 0.111.1 与 public beta 0.115.0！\n")
        result = self.check()
        self.assertEqual(result.returncode, 1, combined_output(result))
        self.assertIn("非数字", combined_output(result))

    def test_text_change_with_same_digits_fails(self) -> None:
        self.snapshot()
        write_text(self.zh, "本模组支持 default 0.111.1 与 public beta 0.114.0。\n")
        result = self.check()
        self.assertEqual(result.returncode, 1, combined_output(result))
        self.assertIn("非数字", combined_output(result))

    def test_line_ending_change_fails(self) -> None:
        self.snapshot()
        self.zh.write_bytes(self.zh.read_bytes().replace(b"\n", b"\r\n"))
        result = self.check()
        self.assertEqual(result.returncode, 1, combined_output(result))
        self.assertIn("非数字", combined_output(result))

    def test_non_md_change_fails(self) -> None:
        self.snapshot()
        write_text(self.note, "changed\n")
        result = self.check()
        self.assertEqual(result.returncode, 1, combined_output(result))
        self.assertIn("说明.txt", combined_output(result))

    def test_added_markdown_fails(self) -> None:
        self.snapshot()
        write_text(self.desc / "新增.md", "新文件\n")
        result = self.check()
        self.assertEqual(result.returncode, 1, combined_output(result))
        self.assertIn("新增.md", combined_output(result))

    def test_removed_markdown_fails(self) -> None:
        self.snapshot()
        self.en.unlink()
        result = self.check()
        self.assertEqual(result.returncode, 1, combined_output(result))
        self.assertIn("示例_英文.md", combined_output(result))

    def test_snapshot_does_not_modify_target(self) -> None:
        before = {
            str(p.relative_to(self.mod)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in self.mod.rglob("*") if p.is_file()
        }
        self.snapshot()
        after = {
            str(p.relative_to(self.mod)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in self.mod.rglob("*") if p.is_file()
        }
        self.assertEqual(before, after)

    def test_default_state_is_outside_mod(self) -> None:
        result = run_cli(
            "description", "snapshot",
            "--mod-root", str(self.mod),
            temp_dir=self.root,
        )
        self.assertEqual(result.returncode, 0, combined_output(result))
        state_file = self.root / "mod-auto-release" / f"description-{hashlib.sha256(str(self.mod.resolve()).lower().encode('utf-8')).hexdigest()[:16]}.json"
        # 路径细节由实现决定，但必须在临时目录下，且不能在 mod 内。
        candidates = list((self.root / "mod-auto-release").glob("*.json"))
        self.assertTrue(candidates, combined_output(result))
        self.assertTrue(all(self.mod.resolve() not in c.resolve().parents for c in candidates))
        self.assertIn("snapshot", combined_output(result).lower())
        _ = state_file

    def test_state_inside_mod_is_rejected(self) -> None:
        inside = self.mod / "snapshot.json"
        result = run_cli(
            "description", "snapshot",
            "--mod-root", str(self.mod),
            "--state", str(inside),
            temp_dir=self.root,
        )
        self.assertEqual(result.returncode, 2, combined_output(result))
        self.assertFalse(inside.exists())

    def test_check_without_snapshot_fails(self) -> None:
        result = self.check()
        self.assertEqual(result.returncode, 2, combined_output(result))
        self.assertIn("snapshot", combined_output(result).lower())

    def test_snapshot_missing_description_fails(self) -> None:
        other = self.root / "NoDescription"
        other.mkdir()
        result = run_cli(
            "description", "snapshot",
            "--mod-root", str(other),
            "--state", str(self.state),
            temp_dir=self.root,
        )
        self.assertEqual(result.returncode, 2, combined_output(result))
        self.assertIn("description", combined_output(result))

    def test_digits_before_after_in_both_files_pass(self) -> None:
        self.snapshot()
        write_text(self.zh, "本 mod 支持 default 0.111.1 与 public beta 0.115.0。\n")
        write_text(self.en, "This mod supports Default 0.111.1 and Public Beta 0.115.0.\n")
        result = self.check()
        self.assertEqual(result.returncode, 0, combined_output(result))


if __name__ == "__main__":
    unittest.main()
