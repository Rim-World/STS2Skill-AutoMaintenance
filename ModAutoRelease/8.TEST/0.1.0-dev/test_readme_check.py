"""README 结构检查的失败方式与验收测试。"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from support import combined_output, run_cli, write_text

ZH = """# 示例 mod

[English](README.en.md) | 简体中文

这是示例 mod 的介绍。

## 仓库结构

示例结构。

## 构建与所需环境

需要 .NET 9 SDK。

## 安装与使用

解压后放入 mods 文件夹。

## 许可证

本项目采用 [MITNC 1.0](https://github.com/the-shop/mitnc) 许可，全文见 [LICENSE](LICENSE)。
"""

EN = """# Example mod

English | [简体中文](README.md)

This is an example mod.

## Repository Structure

Example structure.

## Build and Requirements

Use the .NET 9 SDK.

## Installation and Usage

Extract the archive into the mods folder.

## License

This project uses the [MITNC 1.0](https://github.com/the-shop/mitnc) license. See [LICENSE](LICENSE).
"""


class ReadmeCheckTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="mod-release-readme-")
        self.root = Path(self._tmp.name)
        self.mod = self.root / "ExampleMod"
        self.mod.mkdir()
        write_text(self.mod / "README.md", ZH)
        write_text(self.mod / "README.en.md", EN)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def check(self):
        return run_cli("readme", "check", "--mod-root", str(self.mod), temp_dir=self.root)

    def test_valid_bilingual_readme_passes(self) -> None:
        result = self.check()
        self.assertEqual(result.returncode, 0, combined_output(result))
        self.assertIn("通过", combined_output(result))

    def test_missing_english_readme_fails(self) -> None:
        (self.mod / "README.en.md").unlink()
        result = self.check()
        self.assertEqual(result.returncode, 1, combined_output(result))
        self.assertIn("README.en.md", combined_output(result))

    def test_missing_chinese_readme_fails(self) -> None:
        (self.mod / "README.md").unlink()
        result = self.check()
        self.assertEqual(result.returncode, 1, combined_output(result))
        self.assertIn("README.md", combined_output(result))

    def test_missing_language_link_fails(self) -> None:
        write_text(self.mod / "README.md", ZH.replace("[English](README.en.md) | 简体中文", "简体中文"))
        result = self.check()
        self.assertEqual(result.returncode, 1, combined_output(result))
        self.assertIn("README.en.md", combined_output(result))

    def test_link_inside_code_fence_does_not_count(self) -> None:
        text = ZH.replace("[English](README.en.md) | 简体中文", "```\n[English](README.en.md)\n```")
        write_text(self.mod / "README.md", text)
        result = self.check()
        self.assertEqual(result.returncode, 1, combined_output(result))

    def test_link_after_first_second_level_heading_fails(self) -> None:
        text = ZH.replace("[English](README.en.md) | 简体中文\n\n", "")
        text = text.replace("## 仓库结构\n", "## 仓库结构\n\n[English](README.en.md)\n")
        write_text(self.mod / "README.md", text)
        result = self.check()
        self.assertEqual(result.returncode, 1, combined_output(result))
        self.assertIn("README.en.md", combined_output(result))

    def test_link_on_twentieth_line_passes(self) -> None:
        sections = ZH.split("## 仓库结构", 1)[1]
        filler = "\n".join(f"说明第 {i} 行" for i in range(1, 18))
        text = (
            "# 示例 mod\n\n"
            + filler
            + "\n[English](README.en.md)\n\n## 仓库结构"
            + sections
        )
        write_text(self.mod / "README.md", text)
        lines = text.splitlines()
        self.assertEqual(lines[19], "[English](README.en.md)")
        result = self.check()
        self.assertEqual(result.returncode, 0, combined_output(result))

    def test_link_after_twentieth_line_fails(self) -> None:
        sections = ZH.split("## 仓库结构", 1)[1]
        filler = "\n".join(f"说明第 {i} 行" for i in range(1, 19))
        text = (
            "# 示例 mod\n\n"
            + filler
            + "\n[English](README.en.md)\n\n## 仓库结构"
            + sections
        )
        write_text(self.mod / "README.md", text)
        lines = text.splitlines()
        self.assertEqual(lines[20], "[English](README.en.md)")
        result = self.check()
        self.assertEqual(result.returncode, 1, combined_output(result))
        self.assertIn("20", combined_output(result))

    def test_missing_required_chinese_heading_fails(self) -> None:
        write_text(self.mod / "README.md", ZH.replace("## 仓库结构", "## 项目结构"))
        result = self.check()
        self.assertEqual(result.returncode, 1, combined_output(result))
        self.assertIn("仓库结构", combined_output(result))

    def test_english_heading_case_mismatch_fails(self) -> None:
        write_text(self.mod / "README.en.md", EN.replace("## License", "## license"))
        result = self.check()
        self.assertEqual(result.returncode, 1, combined_output(result))
        self.assertIn("License", combined_output(result))

    def test_heading_inside_code_fence_does_not_count(self) -> None:
        text = ZH.replace("## 许可证\n", "```markdown\n## 许可证\n```\n")
        write_text(self.mod / "README.md", text)
        result = self.check()
        self.assertEqual(result.returncode, 1, combined_output(result))
        self.assertIn("许可证", combined_output(result))

    def test_license_url_only_outside_license_section_fails(self) -> None:
        text = ZH.replace("https://github.com/the-shop/mitnc", "https://example.com/license")
        text = text.replace("这是示例 mod 的介绍。", "这是示例 mod 的介绍。\n\nhttps://github.com/the-shop/mitnc MITNC 1.0")
        write_text(self.mod / "README.md", text)
        result = self.check()
        self.assertEqual(result.returncode, 1, combined_output(result))
        self.assertIn("许可证", combined_output(result))

    def test_license_without_one_point_zero_fails(self) -> None:
        write_text(self.mod / "README.md", ZH.replace("MITNC 1.0", "MITNC"))
        result = self.check()
        self.assertEqual(result.returncode, 1, combined_output(result))

    def test_license_without_mitnc_letters_fails(self) -> None:
        write_text(self.mod / "README.md", ZH.replace("MITNC 1.0", "1.0"))
        result = self.check()
        self.assertEqual(result.returncode, 1, combined_output(result))

    def test_unexpected_heading_produces_warning(self) -> None:
        text = ZH + "\n## 更新日志\n\n这不是用户要求的章节。\n"
        write_text(self.mod / "README.md", text)
        result = self.check()
        self.assertEqual(result.returncode, 0, combined_output(result))
        self.assertIn("更新日志", combined_output(result))
        self.assertIn("警告", combined_output(result))

    def test_relative_link_in_description_is_not_readme_failure(self) -> None:
        text = ZH.replace("这是示例 mod 的介绍。", "这是示例 mod 的介绍。\n\n![图](pics/a.png)")
        write_text(self.mod / "README.md", text)
        result = self.check()
        self.assertEqual(result.returncode, 0, combined_output(result))


if __name__ == "__main__":
    unittest.main()
