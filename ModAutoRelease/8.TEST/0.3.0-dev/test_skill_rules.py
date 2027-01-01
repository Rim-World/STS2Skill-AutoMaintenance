"""技能入口、规则文本、安装与候选包一致性检查。"""

from __future__ import annotations

import hashlib
import os
import unittest
import zipfile
from pathlib import Path

from support import PROJECT_ROOT, SKILL_SOURCE, combined_output, run_cli


def read_skill_text(relative: str) -> str:
    return (SKILL_SOURCE / relative).read_text(encoding="utf-8")


class SkillRuleTests(unittest.TestCase):
    def test_frontmatter_is_manual_only(self) -> None:
        text = read_skill_text("SKILL.md")
        lines = text.splitlines()
        self.assertEqual(lines[0].strip(), "---")
        end = lines.index("---", 1)
        meta: dict[str, str] = {}
        for line in lines[1:end]:
            key, sep, value = line.partition(":")
            self.assertTrue(sep, line)
            meta[key.strip()] = value.strip()
        self.assertEqual(meta.get("name"), "mod-auto-release")
        self.assertTrue(meta.get("description"))
        self.assertEqual(meta.get("disable-model-invocation"), "true")
        self.assertEqual(meta.get("user-invocable"), "true")
        self.assertEqual(
            set(meta),
            {"name", "description", "disable-model-invocation", "user-invocable"},
        )
        self.assertEqual(SKILL_SOURCE.name, "mod-auto-release")

    def test_reference_files_exist(self) -> None:
        for relative in (
            "references/README规则.md",
            "references/发布包核对与发布.md",
            "references/description规则.md",
        ):
            with self.subTest(relative=relative):
                self.assertTrue((SKILL_SOURCE / relative).is_file(), relative)

    def test_skill_requires_manual_call_and_scope(self) -> None:
        text = read_skill_text("SKILL.md")
        self.assertIn("只允许用户显式调用", text)
        self.assertIn("不得自动触发", text)
        self.assertIn("/mod-auto-release", text)
        self.assertIn("DSH", text)
        self.assertIn("description snapshot", text)
        self.assertIn("description check", text)
        self.assertIn("20 字节", text)
        self.assertIn("README.md", text)
        self.assertIn("README.en.md", text)
        self.assertIn("不生成备份", text)
        self.assertIn(".pdb", text)
        self.assertIn("release publish", text)
        self.assertIn("草稿", text)
        self.assertIn("发布前", text)
        self.assertIn("发布后", text)
        self.assertIn("不得覆盖", text)
        self.assertIn("不得修改", text)
        self.assertIn("最终汇报", text)
        self.assertIn("release check", text)
        self.assertIn("已安装", text)

    def test_existing_local_repo_is_the_submission_entry(self) -> None:
        text = read_skill_text("SKILL.md")
        for needle in (
            "已有本地仓库",
            "本地目录名可以与 GitHub 仓库名不同",
            "STS2Mod-Character-Mod-Isolation",
            "STS2Mod-角色mod屏蔽",
            "不需要重新克隆",
            "不得另建克隆",
            "git status --short --branch",
            "git remote -v",
            "git fetch origin",
            "--ff-only",
            "不得覆盖、重置或丢弃",
            "不得用 GitHub API",
            "git commit",
            "git push",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, text)
        readme_rule = read_skill_text("references/README规则.md")
        for needle in ("已有本地仓库", "仓库根目录", "提交并推送"):
            with self.subTest(relative="references/README规则.md", needle=needle):
                self.assertIn(needle, readme_rule)

    def test_description_rule_stays_minimal(self) -> None:
        text = read_skill_text("references/description规则.md")
        self.assertIn("只修改", text)
        self.assertIn("版本号", text)
        self.assertIn("不得修改", text)
        self.assertIn("历史版本", text)
        self.assertIn("不超过 20 字节", text)
        self.assertIn("回滚", text)

    def test_readme_rule_contains_sections_and_boundaries(self) -> None:
        text = read_skill_text("references/README规则.md")
        for needle in (
            "README.md",
            "README.en.md",
            "仓库结构",
            "构建与所需环境",
            "安装与使用",
            "许可证",
            "Repository Structure",
            "Build and Requirements",
            "Installation and Usage",
            "License",
            "https://github.com/the-shop/mitnc",
            "MITNC 1.0",
            "防御性",
            "限制",
            "测试声明",
            "版本信息",
            "更新日志",
            "不生成备份",
            "git 历史",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, text)

    def test_release_rule_uses_new_version_draft_flow_and_excludes_pdb(self) -> None:
        text = read_skill_text("references/发布包核对与发布.md")
        for needle in (
            ".sts2-workshop-uploader",
            ".pdb",
            "逐字节",
            "单一顶层文件夹",
            "新版本",
            "新 tag",
            "草稿",
            "发布前",
            "发布后",
            "在线核对",
            "不得覆盖",
            "不得删除",
            "release publish",
            "release package",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, text)
        self.assertNotIn("--clobber", text)
        self.assertNotIn("同名替换", text)

    def test_cli_version(self) -> None:
        result = run_cli("--version")
        self.assertEqual(result.returncode, 0, combined_output(result))
        self.assertEqual(combined_output(result).strip(), "mod-auto-release 0.3.0-dev")

    def test_source_and_package_snapshot(self) -> None:
        files = sorted(
            p for p in SKILL_SOURCE.rglob("*")
            if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc"
        )
        self.assertGreaterEqual(len(files), 10)

    def test_installed_copies_match_source(self) -> None:
        files = {
            p.relative_to(SKILL_SOURCE).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in SKILL_SOURCE.rglob("*")
            if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc"
        }
        for base in (
            Path(os.environ["USERPROFILE"]) / ".dsh" / "skills" / "mod-auto-release",
            Path(os.environ["USERPROFILE"]) / ".agents" / "skills" / "mod-auto-release",
        ):
            with self.subTest(base=str(base)):
                self.assertTrue(base.is_dir(), f"未安装：{base}")
                installed = {
                    p.relative_to(base).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                    for p in base.rglob("*")
                    if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc"
                }
                self.assertEqual(files, installed)

    def test_package_matches_source(self) -> None:
        package = PROJECT_ROOT / "10.OUTPUT" / "mod-auto-release-0.3.0-dev-r1.zip"
        self.assertTrue(package.is_file(), f"缺少候选包：{package}")
        expected = {
            p.relative_to(SKILL_SOURCE).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in SKILL_SOURCE.rglob("*")
            if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc"
        }
        with zipfile.ZipFile(package) as zf:
            names = [i.filename for i in zf.infolist() if not i.is_dir()]
            self.assertTrue(names)
            for name in names:
                self.assertTrue(name.startswith("mod-auto-release/"), name)
            actual = {
                name[len("mod-auto-release/"):]: hashlib.sha256(zf.read(name)).hexdigest()
                for name in names
            }
        self.assertEqual(expected, actual)


if __name__ == "__main__":
    unittest.main()
