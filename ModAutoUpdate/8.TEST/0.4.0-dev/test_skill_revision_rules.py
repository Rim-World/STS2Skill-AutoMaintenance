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


def frontmatter_value(text: str, key: str) -> str:
    header = text.split("---", 2)[1]
    values = [
        line.split(":", 1)[1].strip()
        for line in header.splitlines()
        if line.startswith(f"{key}:")
    ]
    if len(values) != 1:
        raise AssertionError(f"{key} 应恰好出现一次，实际 {len(values)} 次")
    return values[0]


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

        self.assertIn("### 2. 目标版本的可运行副本（默认复用已有副本）", skill)
        self.assertIn("不论本次是否需要运行测试", skill)
        self.assertIn("已有同版本副本默认可用，直接复用", skill)
        self.assertIn("只有目标版本尚不存在副本目录时", skill)

        self.assertIn("每个目标版本都要准备", runtime)
        self.assertIn("不以本次是否需要运行测试", runtime)
        self.assertIn("已有同版本副本默认可用，直接复用", runtime)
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

    def test_copy_creation_requires_simple_startup_trial(self) -> None:
        skill = read(SKILL)
        runtime = read(RUNTIME)
        spec = read(AUTOUPDATE / "6.SPEC" / "010-初始环境准备契约.md")

        self.assertIn("新建副本时必须做一次简单启动试运行", skill)
        self.assertIn("只有目标版本尚不存在副本目录时", skill)
        self.assertIn("已有同版本副本默认可用，直接复用", skill)
        self.assertIn("不得自行建立、补写或维护副本启动记录", skill)
        self.assertIn("nomods", skill)
        self.assertIn("不加载任何本地或工坊 mod", skill)
        self.assertIn("新建副本的简单启动试运行同样必须先检查进程占用", skill)
        self.assertIn("旧副本存档降级确认规则", skill)
        self.assertIn("只有新建副本时，才完成一次只验证副本本身的简单启动试运行", runtime)
        self.assertIn("只验证副本本身能启动", runtime)
        self.assertIn("nomods", runtime)
        self.assertIn("不加载任何本地或工坊 mod", runtime)
        self.assertIn("不运行 AutoSlayer、卡牌或对局测试", runtime)
        self.assertIn("该标注不跳过新建副本的简单启动试运行", runtime)
        self.assertIn("简单启动试运行也属于启动", runtime)
        self.assertIn("必须先检查游戏进程或其他 Agent 是否占用目标副本", runtime)
        self.assertIn("必须先向用户提示存档降级写回风险并确认", runtime)
        self.assertIn("关闭自己启动的进程", runtime)
        self.assertIn("清理临时启动参数", runtime)
        self.assertIn("不得自行建立、补写或维护副本启动记录", runtime)
        self.assertIn("简单启动试运行", clause(spec, "SP-224"))
        self.assertIn("nomods", clause(spec, "SP-224"))
        self.assertIn("不得为本次试运行另行建立启动记录", clause(spec, "SP-224"))
        self.assertIn("已有同版本副本默认可用", clause(spec, "SP-226a"))
        self.assertIn("不得自行建立、补写或维护任何副本启动记录", clause(spec, "SP-226a"))
        self.assertIn("不得以缺少启动记录为由拒绝复用", clause(spec, "SP-226a"))
        self.assertIn("最终汇报", clause(spec, "SP-226a"))
        sp225 = clause(spec, "SP-225")
        self.assertIn("简单启动试运行", sp225)
        self.assertIn("降级写回风险并确认", sp225)

    def test_existing_copy_is_usable_by_default_without_records(self) -> None:
        skill = read(SKILL)
        runtime = read(RUNTIME)
        spec = read(AUTOUPDATE / "6.SPEC" / "010-初始环境准备契约.md")

        self.assertIn("已有同版本副本默认可用，直接复用", skill)
        self.assertIn("不得要求为已有副本补做简单启动试运行", skill)
        self.assertIn("参考快照先按第 1 节核对完整度", skill)
        self.assertIn("可运行副本按第 2 节准备，已有同版本目录默认复用", skill)
        self.assertNotIn("两类资源都必须核对是否已有满足要求的可用项", skill)
        self.assertIn("目标版本尚不存在同版本副本目录时", runtime)
        self.assertIn("已有同版本副本默认可用并直接复用", runtime)
        self.assertIn("不要求结构核对、不补做简单启动试运行、不检查或建立启动记录", runtime)
        self.assertIn("已有副本在实际使用中发现不可用", runtime)
        self.assertIn("必须在最终汇报中写明副本路径、现象和影响", runtime)
        self.assertIn("不得另建第二份", runtime)
        self.assertIn("缺少同版本完整来源", runtime)
        self.assertIn("请用户提供或安装", runtime)
        self.assertIn("不得用相邻版本", runtime)

        sp226a = clause(spec, "SP-226a")
        self.assertIn("已有同版本副本默认可用", sp226a)
        self.assertIn("不得要求为已有副本补做简单启动试运行", sp226a)
        self.assertIn("不得自行建立、补写或维护任何副本启动记录", sp226a)
        self.assertIn("不得以缺少启动记录为由拒绝复用", sp226a)
        self.assertIn("最终汇报", sp226a)
        sp220 = clause(spec, "SP-220")
        self.assertIn("尚不存在同版本副本目录时", sp220)
        self.assertNotIn("补做", sp220)
        self.assertIn("已有同版本目录时不得另建", sp220)
        sp226b = clause(spec, "SP-226b")
        self.assertIn("最终汇报", sp226b)
        self.assertIn("请用户提供或安装", sp226b)
        self.assertIn("不依赖该副本的静态工作可以继续", sp226b)
        sp213 = clause(spec, "SP-213")
        self.assertIn("不得把结构核对、试运行或启动记录作为复用条件", sp213)
        design = read(AUTOUPDATE / "1.PRD" / "007-精简设计.md")
        self.assertIn("每个目标版本都准备可运行副本", design)
        self.assertIn("不可用或试运行失败在最终汇报中说明", design)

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
            "尚未实际启动过",
            "未启动过的副本仍是已核实的可复用副本",
            "待启动验证",
            "只代表「副本已准备",
            "建立或首次复用",
            "初版只给事实和下一步，不自动改写 mod、不判断全部兼容性、不运行游戏",
            "启动验证记录",
            "已有通过记录",
            "已有同版本副本只有结构核对",
            "只有结构核对、没有启动验证记录",
            "补做一次简单启动试运行",
            "先在本副本补做",
            "不重复试运行",
            "结构核对和简单启动试运行均通过",
            "两类资源都必须先核对是否已有满足要求的可用项",
            "两类资源都必须核对是否已有满足要求的可用项",
            "每个目标版本都核对可运行副本；没有现成可用副本时",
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
        self.assertIn("SP-252", spec_011)
        self.assertIn("SP-253", spec_011)
        self.assertIn("SP-254", spec_011)
        self.assertIn("SP-227 至 SP-254", sdd_010)

    def test_trigger_description_is_focused_and_covers_repair(self) -> None:
        skill = read(SKILL)
        description = frontmatter_value(skill, "description")
        for phrase in (
            "维护或修复《杀戮尖塔 2》已有 mod 时使用",
            "游戏更新后的版本适配",
            "修复 mod 缺陷或调整行为",
            "检查或补齐参考快照",
            "准备运行副本",
            "比较版本差异",
            "检查基础 mod 依赖",
            "只做这些查询或比较也可以使用",
        ):
            self.assertIn(phrase, description)
        for excluded in ("独立审阅", "最终验证", "文档收口", "当前初版"):
            self.assertNotIn(excluded, description)

    def test_skill_feedback_is_required_for_every_use(self) -> None:
        skill = read(SKILL)
        review = read(REVIEW)
        spec = read(AUTOUPDATE / "6.SPEC" / "011-审阅验证与文档收口契约.md")

        self.assertIn("## 使用反馈", skill)
        self.assertIn("每次使用本技能时（含只读查询和只生成快照）", skill)
        self.assertIn("在最终汇报中单列「技能反馈」", skill)
        self.assertIn("没有发现时写「无」", skill)
        self.assertIn("**脚本问题**", skill)
        self.assertIn("**流程问题**", skill)
        self.assertIn("**改进建议**", skill)
        self.assertIn("每条反馈写清种类、位置、触发条件、实际现象与影响", skill)
        self.assertIn("关键错误输出、退出码和可取得的日志路径", skill)
        self.assertIn("标「未确认」并写确认方法", skill)
        self.assertIn("不为寻找反馈额外审查技能", skill)
        self.assertIn("反馈写法示例（虚构内容，仅展示格式）", skill)
        self.assertIn("**脚本问题**：`python scripts/autoupdate.py deps check", skill)
        self.assertIn("**无发现**：无。", skill)

        self.assertIn("只读查询和只生成快照同样适用", review)
        self.assertIn("单列本次使用技能时实际发现的脚本问题、流程问题或改进建议", review)
        self.assertIn("没有发现时写「无」", review)
        self.assertIn("未确认的写明确认方法", review)
        self.assertIn("不为寻找反馈额外审查技能", review)

        sp252 = clause(spec, "SP-252")
        self.assertIn("只读查询和只生成参考快照", sp252)
        self.assertIn("在最终汇报中单列「技能反馈」", sp252)
        self.assertIn("没有发现时必须写「无」", sp252)
        self.assertIn("不得编造", sp252)
        sp253 = clause(spec, "SP-253")
        self.assertIn("脚本问题、流程问题或改进建议", sp253)
        self.assertIn("位置、触发条件和实际现象与影响", sp253)
        self.assertIn("关键错误输出与退出码", sp253)
        self.assertIn("标「未确认」并写确认方法", sp253)
        self.assertIn("不得为寻找反馈额外审查技能或扩大任务范围", sp252)

    def test_skill_feedback_keeps_authorization_boundaries(self) -> None:
        skill = read(SKILL)
        review = read(REVIEW)
        spec = read(AUTOUPDATE / "6.SPEC" / "011-审阅验证与文档收口契约.md")

        self.assertIn("不得编造反馈", skill)
        self.assertIn("待维护 mod 自身的错误", skill)
        self.assertIn("技能说明或退出码表已明确解释的正常结果", skill)
        self.assertIn("不得为反馈擅自修改已安装技能、脚本或目标项目规则", skill)
        self.assertIn("不得自动上传或发送反馈", skill)
        self.assertIn("阻塞当前任务时，仍按原规则及时汇报", skill)
        self.assertIn("再次列出", skill)
        self.assertIn("不得把待维护 mod 自身的问题", review)
        self.assertIn("不得为反馈擅自修改技能或自动上传", review)

        sp252 = clause(spec, "SP-252")
        self.assertIn("待维护 mod 自身的问题", sp252)
        self.assertIn("已明确解释的正常结果", sp252)
        sp254 = clause(spec, "SP-254")
        self.assertIn("不得扩大任务授权", sp254)
        self.assertIn("不得为反馈擅自修改已安装技能、脚本或目标项目规则", sp254)
        self.assertIn("不得自动上传或发送反馈", sp254)
        self.assertIn("及时汇报", sp254)
        self.assertIn("再次列出", sp254)

        design = read(AUTOUPDATE / "1.PRD" / "007-精简设计.md")
        sdd_010 = read(AUTOUPDATE / "5.SDD" / "010-维护审阅与文档收口流程.md")
        sdd_008 = read(AUTOUPDATE / "5.SDD" / "008-第一版工具结构.md")
        self.assertIn("使用反馈", design)
        self.assertIn("所有使用场景", sdd_010)
        self.assertIn("r12", sdd_008)
        for path in (
            AUTOUPDATE / "README.md",
            AUTOUPDATE / "9.SRC" / "README.md",
        ):
            with self.subTest(path=str(path.relative_to(ROOT))):
                self.assertIn("使用反馈", read(path))
        root_readme = read(ROOT / "README.md")
        self.assertIn("ModAutoUpdate", root_readme)
        self.assertIn("ModAutoRelease", root_readme)

    def test_historical_rule_notes_are_not_marked_current(self) -> None:
        historical = read(AUTOUPDATE / "3.DOCS" / "007-T-初始环境准备归并核验.md")
        docs_index = read(AUTOUPDATE / "3.DOCS" / "DOCS.md")
        later_report = read(AUTOUPDATE / "3.DOCS" / "013-T-运行副本与审阅规则修订核验.md")
        later_cases = read(AUTOUPDATE / "8.TEST" / "0.4.0-dev" / "TEST_CASES-05.md")
        self.assertIn("不再作为现行规则", historical)
        self.assertIn("已被", historical)
        self.assertIn("历史核验", docs_index)
        self.assertIn("015-S", later_report)
        self.assertIn("TEST_CASES-06", later_cases)
        plan_015 = read(AUTOUPDATE / "2.PLANS" / "015-S-副本建立时强制简单试运行.md")
        report_014 = read(AUTOUPDATE / "3.DOCS" / "014-T-副本建立简单试运行核验.md")
        cases_06 = read(AUTOUPDATE / "8.TEST" / "0.4.0-dev" / "TEST_CASES-06.md")
        self.assertIn("016-S", plan_015)
        self.assertIn("016-S", report_014)
        self.assertIn("TEST_CASES-07", cases_06)

    def test_latest_changelog_and_output_describe_r12(self) -> None:
        changelog = read(AUTOUPDATE / "9.SRC" / "CHANGELOG.md")
        latest = changelog.split("## [", 1)[1].split("\n## [", 1)[0]
        self.assertIn("修订 12", latest)
        self.assertIn("本机用户目录", latest)
        self.assertIn("全量", latest)
        self.assertIn("压缩包", latest)
        self.assertIn("本地门禁", latest)
        output = read(AUTOUPDATE / "10.OUTPUT" / "OUTPUT.md")
        self.assertIn("mod-auto-update-0.4.0-dev-r12.zip", output)
        self.assertIn("均已同步为 r12", output)
        self.assertNotIn("当前 r10 候选包", output)
        design = read(AUTOUPDATE / "1.PRD" / "007-精简设计.md")
        self.assertIn("当前修订候选 r12", design)
        readme = read(AUTOUPDATE / "README.md")
        self.assertIn("nomods", readme)
        self.assertIn("不自动启动游戏", readme)
        self.assertIn("默认可用", readme)
        self.assertIn("使用反馈", readme)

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

    def test_r12_package_matches_skill_source(self) -> None:
        package = AUTOUPDATE / "10.OUTPUT" / "mod-auto-update-0.4.0-dev-r12.zip"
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
