#!/usr/bin/env python3
"""技能规则修订的结构与一致性检查。"""

from __future__ import annotations

import os
from pathlib import Path
import unittest
from zipfile import ZipFile


AUTOUPDATE = Path(__file__).resolve().parents[2]
ROOT = AUTOUPDATE.parent
SKILL_DIR = AUTOUPDATE / "9.SRC" / "mod-auto-update"
SKILL = SKILL_DIR / "SKILL.md"
RUNTIME = SKILL_DIR / "references" / "runtime-copy.md"
REVIEW = SKILL_DIR / "references" / "review-and-report.md"
EVIDENCE = AUTOUPDATE / "3.DOCS" / "012-E-创意工坊按游戏分支分发核实.md"


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def clause(text: str, number: str) -> str:
    marker = f"- {number}："
    lines = [line for line in text.splitlines() if line.startswith(marker)]
    if len(lines) != 1:
        raise AssertionError(f"{number} 应恰好出现一次，实际 {len(lines)} 次")
    return lines[0]


def source_files() -> dict[str, bytes]:
    return {
        path.relative_to(SKILL_DIR).as_posix(): path.read_bytes()
        for path in SKILL_DIR.rglob("*")
        if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".pyc"
    }


class SkillRevisionTests(unittest.TestCase):
    def test_runtime_copy_is_prepared_for_every_target_version(self) -> None:
        skill = read(SKILL)
        runtime = read(RUNTIME)
        spec = read(AUTOUPDATE / "6.SPEC" / "010-初始环境准备契约.md")

        self.assertIn("### 2. 目标版本的可运行副本（每次核对）", skill)
        self.assertIn("不论本次是否需要运行测试", skill)
        self.assertIn("已有经核实可用的同版本副本", skill)
        self.assertIn("没有现成可用副本", skill)

        self.assertIn("每个目标版本都要准备", runtime)
        self.assertIn("不以本次是否需要运行测试", runtime)
        self.assertIn("已有经核实可用的同版本副本时直接复用", runtime)
        self.assertIn("跳过：本次不进行运行测试", runtime)

        sp216 = clause(spec, "SP-216")
        self.assertIn("每个目标版本", sp216)
        self.assertIn("不以本次是否需要", sp216)

    def test_missing_copy_is_built_with_standing_authorization(self) -> None:
        runtime = read(RUNTIME)
        spec = read(AUTOUPDATE / "6.SPEC" / "010-初始环境准备契约.md")

        self.assertIn("按用户授权直接新建", runtime)
        self.assertIn("不逐次停下询问", runtime)
        self.assertIn("不以本次是否需要", runtime)
        self.assertNotIn("静态工作不准备副本", runtime)
        self.assertNotIn("不得预先复制备用", runtime)

        sp220 = clause(spec, "SP-220")
        self.assertIn("按用户授权直接新建", sp220)
        self.assertIn("不以本次是否需要运行验证为前提", sp220)
        self.assertIn("不得因为本次只做静态工作而跳过", sp220)

    def test_static_work_still_prepares_copy_but_can_skip_running(self) -> None:
        runtime = read(RUNTIME)
        spec = read(AUTOUPDATE / "6.SPEC" / "010-初始环境准备契约.md")
        self.assertIn("只做静态比较、修改源码或编译构建也要准备", runtime)
        self.assertIn("跳过：本次不进行运行测试", runtime)
        self.assertIn(
            "运行低于当前最新云存档 schema 的旧版本副本前",
            runtime.replace("**", ""),
        )
        self.assertNotIn("可运行副本只在本次需要", spec)
        self.assertNotIn("需要可运行副本时也必须先核对已有副本", spec)

    def test_copy_reuse_and_missing_source_boundaries_are_defined(self) -> None:
        runtime = read(RUNTIME)
        spec = read(AUTOUPDATE / "6.SPEC" / "010-初始环境准备契约.md")
        self.assertIn("可复用条件以结构核对通过为准", runtime)
        self.assertIn("尚未实际启动过", runtime)
        self.assertIn("不得再复制第二份", runtime)
        self.assertIn("缺少同版本完整来源", runtime)
        self.assertIn("请用户提供或安装", runtime)
        self.assertIn("不得用相邻版本", runtime)

        sp226a = clause(spec, "SP-226a")
        self.assertIn("结构核对通过", sp226a)
        self.assertIn("尚未实际启动过", sp226a)
        self.assertIn("不得再复制第二份", sp226a)
        sp226b = clause(spec, "SP-226b")
        self.assertIn("记录阻塞", sp226b)
        self.assertIn("请用户提供或安装", sp226b)
        self.assertIn("不依赖该副本的静态工作可以继续", sp226b)

    def test_historical_materials_are_required_before_review(self) -> None:
        skill = read(SKILL)
        review = read(REVIEW)
        spec = read(AUTOUPDATE / "6.SPEC" / "011-审阅验证与文档收口契约.md")

        required_sources = (
            "需求、设计、契约、计划、变更与维护记录、测试与审阅报告、"
            "上一版本的用户确认、已知限制和未关闭问题"
        )
        self.assertIn(required_sources, review)
        self.assertIn("历史资料", skill)
        self.assertIn("历史决策", skill)
        sp250 = clause(spec, "SP-250")
        self.assertIn("开工前", sp250)
        self.assertIn("既有需求与决策", sp250)
        self.assertIn("上一版本的测试或用户确认", sp250)

    def test_p0_p1_calibration_keeps_real_problems_at_original_severity(self) -> None:
        review = read(REVIEW)
        spec = read(AUTOUPDATE / "6.SPEC" / "011-审阅验证与文档收口契约.md")

        self.assertIn("P0、P1 通常很少", review)
        self.assertIn("必须有可定位的证据", review)
        self.assertIn("不得因为上一版本测试过就压低真实问题", review)
        self.assertIn("真实的新崩溃", review)
        self.assertIn("不得因为上一版本测试过就压低真实问题", clause(spec, "SP-251"))
        self.assertIn("P0、P1 通常很少", clause(spec, "SP-251"))

    def test_review_templates_include_history_and_calibration(self) -> None:
        review = read(REVIEW)
        template_a = review.split("### 模板 A", 1)[1].split("### 模板 B", 1)[0]
        template_b = review.split("### 模板 B", 1)[1].split("## 5.", 1)[0]
        for template in (template_a, template_b):
            self.assertIn("相关历史资料与已接受决策", template)
            self.assertIn("P0、P1", template)
        self.assertIn("先查历史", template_a)
        self.assertIn(
            "已接受限制、假设风险和缺少全量重测不直接算新增",
            template_a,
        )
        self.assertNotIn("按第 2.2 节", template_a)
        self.assertIn("列出实际读取的历史资料", template_a)
        self.assertIn("按历史基线定级", template_b)

    def test_current_entry_docs_drop_old_on_demand_runtime_trigger(self) -> None:
        current_docs = [
            SKILL,
            RUNTIME,
            REVIEW,
            ROOT / "README.md",
            AUTOUPDATE / "README.md",
            AUTOUPDATE / "1.PRD" / "007-精简设计.md",
            AUTOUPDATE / "5.SDD" / "008-第一版工具结构.md",
            AUTOUPDATE / "5.SDD" / "010-维护审阅与文档收口流程.md",
            AUTOUPDATE / "6.SPEC" / "SPEC.md",
            AUTOUPDATE / "6.SPEC" / "010-初始环境准备契约.md",
            AUTOUPDATE / "6.SPEC" / "011-审阅验证与文档收口契约.md",
            AUTOUPDATE / "9.SRC" / "README.md",
            AUTOUPDATE / "10.OUTPUT" / "OUTPUT.md",
        ]
        stale_phrases = (
            "只做静态工作时不复制游戏",
            "静态工作不准备副本",
            "按需使用的可运行副本",
            "按需使用的**可运行游戏副本**",
            "只在本次需要加载、探针",
            "可运行副本只在本次需要",
            "可运行副本只在本次需要启动游戏验证时核对或准备",
            "需要时也先检查已有副本",
            "按需核对",
            "是按需步骤",
        )
        for path in current_docs:
            content = read(path)
            for phrase in stale_phrases:
                with self.subTest(path=str(path.relative_to(ROOT)), phrase=phrase):
                    self.assertNotIn(phrase, content)

    def test_contracts_and_design_traces_cover_new_clauses(self) -> None:
        spec_011 = read(AUTOUPDATE / "6.SPEC" / "011-审阅验证与文档收口契约.md")
        sdd_010 = read(AUTOUPDATE / "5.SDD" / "010-维护审阅与文档收口流程.md")
        self.assertIn("SP-250", spec_011)
        self.assertIn("SP-251", spec_011)
        self.assertIn("SP-227 至 SP-251", sdd_010)

    def test_historical_rule_notes_are_not_marked_current(self) -> None:
        historical = read(AUTOUPDATE / "3.DOCS" / "007-T-初始环境准备归并核验.md")
        docs_index = read(AUTOUPDATE / "3.DOCS" / "DOCS.md")
        self.assertIn("不再作为现行规则", historical)
        self.assertIn("已被", historical)
        self.assertIn("历史核验", docs_index)

    def test_latest_changelog_and_output_describe_r6(self) -> None:
        changelog = read(AUTOUPDATE / "9.SRC" / "CHANGELOG.md")
        latest = changelog.split("## [", 1)[1].split("\n## [", 1)[0]
        self.assertIn("修订 6", latest)
        self.assertIn("每个目标版本", latest)
        self.assertIn("SP-226a", latest)
        output = read(AUTOUPDATE / "10.OUTPUT" / "OUTPUT.md")
        self.assertIn("mod-auto-update-0.4.0-dev-r6.zip", output)
        self.assertIn("均已同步为 r6", output)
        self.assertNotIn("当前 r5 候选包", output)

    def test_evidence_report_distinguishes_workshop_and_ritsulib(self) -> None:
        self.assertTrue(EVIDENCE.is_file(), f"缺少证据报告：{EVIDENCE}")
        evidence = read(EVIDENCE)
        for phrase in (
            "Versioning Support for Game Branches",
            "SetRequiredGameVersions",
            "variant pack",
            "ritsulib-variants.manifest",
            "没有依赖 Steam",
            "用户记忆",
            "只有两个宿主版本跨越 manifest 中的兼容基线",
            "BAKAOLC/STS2-WorkshopUploaderMod/blob",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, evidence)
        self.assertNotIn("确实会加载不同的兼容运行库", evidence)
        self.assertNotIn("BAKAOLC/STS2-WorkshopUploader/blob", evidence)

    def test_installed_copies_match_skill_source(self) -> None:
        expected = source_files()
        self.assertEqual(len(expected), 15)
        home = Path(os.environ.get("USERPROFILE") or Path.home())
        for relative in (
            Path(".dsh") / "skills" / "mod-auto-update",
            Path(".agents") / "skills" / "mod-auto-update",
        ):
            target = home / relative
            with self.subTest(target=str(target)):
                self.assertTrue(target.is_dir(), f"缺少安装目录：{target}")
                installed = {
                    path.relative_to(target).as_posix(): path.read_bytes()
                    for path in target.rglob("*")
                    if path.is_file()
                    and "__pycache__" not in path.parts
                    and path.suffix != ".pyc"
                }
                self.assertEqual(set(installed), set(expected))
                for name, data in expected.items():
                    self.assertEqual(installed[name], data, name)

    def test_r6_package_matches_skill_source(self) -> None:
        package = AUTOUPDATE / "10.OUTPUT" / "mod-auto-update-0.4.0-dev-r6.zip"
        self.assertTrue(package.is_file(), f"缺少候选包：{package}")
        expected = source_files()
        with ZipFile(package) as archive:
            names = [
                name
                for name in archive.namelist()
                if not name.endswith("/")
            ]
            self.assertEqual(len(names), len(expected))
            installed = {
                name.removeprefix("mod-auto-update/"): archive.read(name)
                for name in names
            }
        self.assertEqual(set(installed), set(expected))
        for name, data in expected.items():
            self.assertEqual(installed[name], data, name)


if __name__ == "__main__":
    unittest.main(verbosity=2)
