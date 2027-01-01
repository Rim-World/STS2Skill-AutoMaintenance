#!/usr/bin/env python3
"""针对全面审计报告 F-01 至 F-05 修复项的单元与集成测试。"""

from __future__ import annotations

import json
import os
import struct
import subprocess
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path


HERE = Path(__file__).resolve().parent
AUTOUPDATE_DIR = HERE.parents[1]
TOOL = AUTOUPDATE_DIR / "9.SRC" / "mod-auto-update" / "scripts" / "autoupdate.py"
WORK = HERE / "work" / f"test-audit-fixes-{datetime.now():%Y%m%d-%H%M%S-%f}"

sys.dont_write_bytecode = True
sys.path.insert(0, str(TOOL.parent))

from autoupdate_lib.config import Config  # noqa: E402
from autoupdate_lib.dependencies import check_dependencies, render_dependency_report  # noqa: E402
from autoupdate_lib.diffing import compare_snapshots, render_diff  # noqa: E402
from autoupdate_lib.github import ApiResponse, GitHubApi, UpstreamInfo, query_latest  # noqa: E402
from autoupdate_lib.pck import PckError, read_pck_index  # noqa: E402
from autoupdate_lib import versions  # noqa: E402


def fake_upstream(version: str = "0.6.26", fallback_note: str | None = None) -> UpstreamInfo:
    return UpstreamInfo(
        status="ok",
        version=version,
        source_kind="release",
        source_url=f"https://github.com/example/release/v{version}",
        queried_at="2026-12-25T22:10:00+08:00",
        error=None,
        fallback_note=fallback_note,
    )


def state_of(base: Path) -> list[tuple[str, int, int]]:
    return [
        (path.relative_to(base).as_posix(), path.stat().st_size, path.stat().st_mtime_ns)
        for path in sorted(base.rglob("*"))
        if path.is_file()
    ]


class GitHubFallbackTests(unittest.TestCase):
    NOW = datetime(2026, 12, 25, 22, 10, tzinfo=timezone(timedelta(hours=8)))

    class StubGitHubApi(GitHubApi):
        def __init__(
            self,
            gh_responses: dict[str, ApiResponse],
            urllib_responses: dict[str, ApiResponse],
        ) -> None:
            super().__init__(gh_executable="fake-gh")
            self._gh_responses = gh_responses
            self._urllib_responses = urllib_responses
            self.gh_calls: list[str] = []
            self.urllib_calls: list[str] = []

        def _get_with_gh(self, endpoint: str) -> ApiResponse:
            self.gh_calls.append(endpoint)
            return self._gh_responses[endpoint]

        def _get_with_urllib(self, endpoint: str) -> ApiResponse:
            self.urllib_calls.append(endpoint)
            return self._urllib_responses[endpoint]

    def test_gh_auth_failure_falls_back_to_urllib_with_note(self) -> None:
        endpoint = "repos/owner/repo/releases/latest"
        api = self.StubGitHubApi(
            gh_responses={
                endpoint: ApiResponse(None, 401, "gh api 失败：HTTP 401：token expired")
            },
            urllib_responses={
                endpoint: ApiResponse(
                    {
                        "tag_name": "v0.6.26",
                        "html_url": "https://github.com/owner/repo/releases/tag/v0.6.26",
                    },
                    200,
                    None,
                )
            },
        )
        result = query_latest("owner/repo", api=api, now=self.NOW)
        self.assertEqual(result.status, "ok")
        self.assertEqual(result.version, "0.6.26")
        self.assertEqual(api.gh_calls, [endpoint])
        self.assertEqual(api.urllib_calls, [endpoint])
        self.assertIsNotNone(result.fallback_note)
        self.assertIn("匿名 HTTPS", result.fallback_note)

    def test_gh_404_does_not_fallback_and_queries_tags(self) -> None:
        release_ep = "repos/owner/repo/releases/latest"
        tags_ep = "repos/owner/repo/tags?per_page=100"
        api = self.StubGitHubApi(
            gh_responses={
                release_ep: ApiResponse(None, 404, "gh api 失败：HTTP 404：Not Found"),
                tags_ep: ApiResponse([{"name": "v1.2.3"}], 200, None),
            },
            urllib_responses={},
        )
        result = query_latest("owner/repo", api=api, now=self.NOW)
        self.assertEqual(result.status, "ok")
        self.assertEqual(result.version, "1.2.3")
        self.assertEqual(result.source_kind, "tag")
        self.assertEqual(api.urllib_calls, [])
        self.assertIsNone(result.fallback_note)

    def test_gh_and_urllib_both_fail_combines_errors(self) -> None:
        endpoint = "repos/owner/repo/releases/latest"
        api = self.StubGitHubApi(
            gh_responses={endpoint: ApiResponse(None, None, "gh api 失败：未登录")},
            urllib_responses={endpoint: ApiResponse(None, 403, "GitHub REST HTTP 403：Forbidden")},
        )
        result = query_latest("owner/repo", api=api, now=self.NOW)
        self.assertEqual(result.status, "unknown")
        self.assertIsNotNone(result.error)
        self.assertIn("gh api", result.error)
        self.assertIn("HTTP 403", result.error)


class DependencyAuditFixTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        WORK.mkdir(parents=True, exist_ok=True)

    def setUp(self) -> None:
        self.case = WORK / self._testMethodName
        self.case.mkdir(parents=True, exist_ok=True)
        self.snapshot_root = self.case / "reference"
        self.snapshot_root.mkdir()
        self.target = self.case / "target"
        self.target.mkdir()
        self.installed = self.case / "installed"
        self.installed.mkdir()

    def make_config(self) -> Config:
        path = self.case / "config.json"
        path.write_text(
            json.dumps(
                {
                    "snapshot_root": str(self.snapshot_root),
                    "game_dirs": [],
                    "ilspycmd": "ilspycmd",
                    "installed_mod_dirs": [str(self.installed)],
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
        return Config.load(str(path))

    def write_manifest(self, min_version: str = "0.6.19") -> None:
        path = self.target / "9.SRC" / "mod_manifest.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(
                {
                    "id": "DemoMod",
                    "version": "1.0.0",
                    "min_game_version": "0.115.0",
                    "dependencies": [{"id": "STS2-RitsuLib", "min_version": min_version}],
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

    def write_installed(self, version: str = "0.6.26") -> None:
        path = self.installed / "ritsu" / "mod_manifest.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps({"id": "STS2-RitsuLib", "version": version, "dependencies": []}),
            encoding="utf-8",
        )

    def test_outdated_package_ref_flagged_even_when_local_is_current(self) -> None:
        self.write_manifest(min_version="0.6.19")
        self.write_installed(version="0.6.26")
        csproj = self.target / "9.SRC" / "Demo.csproj"
        csproj.write_text(
            '<Project Sdk="Microsoft.NET.Sdk">\n'
            "  <ItemGroup>\n"
            '    <PackageReference Include="STS2.RitsuLib" Version="0.6.19" />\n'
            "  </ItemGroup>\n"
            "</Project>\n",
            encoding="utf-8",
        )
        report = check_dependencies(
            self.target,
            self.make_config(),
            upstream_lookup=lambda _repo: fake_upstream("0.6.26", fallback_note="gh 失败，已回退匿名 HTTPS"),
        )
        item = report.dependencies[0]
        self.assertEqual(item.status, "current")
        self.assertEqual(report.exit_code, 0)
        self.assertEqual(len(item.outdated_compile_refs), 1)
        text = render_dependency_report(report)
        self.assertIn("工程引用对比", text)
        self.assertIn("落后于上游", text)
        self.assertIn("0.6.19", text)
        self.assertIn("匿名 HTTPS", text)
        self.assertNotIn("已知版本没有落后于上游", text)

    def test_aligned_package_ref_has_no_outdated_warning(self) -> None:
        self.write_manifest(min_version="0.6.26")
        self.write_installed(version="0.6.26")
        csproj = self.target / "9.SRC" / "Demo.csproj"
        csproj.write_text(
            '<Project Sdk="Microsoft.NET.Sdk">\n'
            "  <ItemGroup>\n"
            '    <PackageReference Include="STS2.RitsuLib" Version="0.6.26" />\n'
            "  </ItemGroup>\n"
            "</Project>\n",
            encoding="utf-8",
        )
        report = check_dependencies(
            self.target,
            self.make_config(),
            upstream_lookup=lambda _repo: fake_upstream("0.6.26"),
        )
        item = report.dependencies[0]
        self.assertEqual(item.status, "current")
        self.assertEqual(item.outdated_compile_refs, [])
        text = render_dependency_report(report)
        self.assertIn("已知版本没有落后于上游", text)

    def test_csproj_later_unconditional_property_overrides_earlier(self) -> None:
        self.write_manifest(min_version="0.6.24")
        self.write_installed(version="0.6.26")
        csproj = self.target / "9.SRC" / "Demo.csproj"
        csproj.write_text(
            '<Project Sdk="Microsoft.NET.Sdk">\n'
            "  <PropertyGroup>\n"
            "    <RitsuLibCompatTarget>0.111.0</RitsuLibCompatTarget>\n"
            "  </PropertyGroup>\n"
            "  <PropertyGroup>\n"
            "    <RitsuLibCompatTarget>0.115.0</RitsuLibCompatTarget>\n"
            "  </PropertyGroup>\n"
            "  <ItemGroup>\n"
            '    <Reference Include="STS2-RitsuLib" HintPath="$(Root)/compat/$(RitsuLibCompatTarget)/STS2-RitsuLib.dll" />\n'
            "  </ItemGroup>\n"
            "</Project>\n",
            encoding="utf-8",
        )
        report = check_dependencies(
            self.target,
            self.make_config(),
            upstream_lookup=lambda _repo: fake_upstream("0.6.26"),
        )
        assemblies = [ref for ref in report.dependencies[0].compile_refs if ref.kind == "assembly"]
        self.assertEqual(assemblies[0].compat_target, "0.115.0")

    def test_csproj_conditional_property_and_directory_build_props_noted(self) -> None:
        self.write_manifest(min_version="0.6.24")
        self.write_installed(version="0.6.26")
        (self.target / "9.SRC" / "Directory.Build.props").write_text("<Project />", encoding="utf-8")
        csproj = self.target / "9.SRC" / "Demo.csproj"
        csproj.write_text(
            '<Project Sdk="Microsoft.NET.Sdk">\n'
            "  <PropertyGroup Condition=\"'$(Configuration)' == 'Release'\">\n"
            "    <RitsuLibCompatTarget>0.115.0</RitsuLibCompatTarget>\n"
            "  </PropertyGroup>\n"
            "  <ItemGroup>\n"
            '    <Reference Include="STS2-RitsuLib" HintPath="$(Root)/compat/$(RitsuLibCompatTarget)/STS2-RitsuLib.dll" />\n'
            "  </ItemGroup>\n"
            "</Project>\n",
            encoding="utf-8",
        )
        report = check_dependencies(
            self.target,
            self.make_config(),
            upstream_lookup=lambda _repo: fake_upstream("0.6.26"),
        )
        self.assertTrue(any("Condition" in note for note in report.notes))
        self.assertTrue(any("Directory.Build.props" in note for note in report.notes))


class DiffModFilterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        WORK.mkdir(parents=True, exist_ok=True)

    def setUp(self) -> None:
        self.case = WORK / self._testMethodName
        self.case.mkdir(parents=True, exist_ok=True)
        self.snapshot_root = self.case / "reference"
        self.snapshot_root.mkdir()
        self.config_path = self.case / "config.json"
        self.config_path.write_text(
            json.dumps(
                {
                    "snapshot_root": str(self.snapshot_root),
                    "game_dirs": [],
                    "ilspycmd": "ilspycmd",
                }
            ),
            encoding="utf-8",
        )

    def make_snapshot(
        self,
        version: str,
        sources: dict[str, str],
        localization: dict[str, str],
        filelist: str,
    ) -> None:
        directory = self.snapshot_root / f"v{version}"
        directory.mkdir(parents=True)
        (directory / "README.md").write_text(f"# v{version}\n", encoding="utf-8")
        assemblies = directory / "assemblies"
        assemblies.mkdir()
        (assemblies / "sts2.dll").write_bytes(b"dll")
        (assemblies / "sts2.xml").write_bytes(b"xml")
        for relative, content in sources.items():
            path = directory / "decompiled" / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
        for relative, content in localization.items():
            path = directory / "localization" / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
        (directory / "filelist.txt").write_text(filelist, encoding="utf-8")

    def run_cli(self, *args: str) -> subprocess.CompletedProcess[str]:
        env = os.environ.copy()
        env.pop("MOD_AUTO_UPDATE_CONFIG", None)
        return subprocess.run(
            [sys.executable, "-B", str(TOOL), "--config", str(self.config_path), *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=env,
            cwd=str(AUTOUPDATE_DIR),
            check=False,
        )

    def test_diff_mod_root_filters_sources_localization_and_resources(self) -> None:
        self.make_snapshot(
            "0.114.0",
            sources={
                "Combat/HitCard.cs": "class HitCard { int A = 1; }\n",
                "Combat/UnrelatedEnemy.cs": "class UnrelatedEnemy { int B = 1; }\n",
                "Relics/RemovedRelic.cs": "class RemovedRelic {}\n",
            },
            localization={
                "eng/cards.json": json.dumps(
                    {"HIT_CARD.title": "Hit", "OTHER_CARD.title": "Other"}
                ),
                "zhs/cards.json": json.dumps(
                    {"HIT_CARD.title": "打击", "OTHER_CARD.title": "其他"}
                ),
            },
            filelist=(
                "scenes/ui/hit_panel.tscn\t100\n"
                "scenes/ui/other_panel.tscn\t200\n"
            ),
        )
        self.make_snapshot(
            "0.115.0",
            sources={
                "Combat/HitCard.cs": "class HitCard { int A = 2; }\n",
                "Combat/UnrelatedEnemy.cs": "class UnrelatedEnemy { int B = 2; }\n",
                "Relics/NewRelic.cs": "class NewRelic {}\n",
            },
            localization={
                "eng/cards.json": json.dumps(
                    {"HIT_CARD.title": "Hit+", "OTHER_CARD.title": "Other+"}
                ),
                "zhs/cards.json": json.dumps(
                    {"HIT_CARD.title": "打击+", "OTHER_CARD.title": "其他+"}
                ),
            },
            filelist=(
                "scenes/ui/hit_panel.tscn\t150\n"
                "scenes/ui/other_panel.tscn\t250\n"
            ),
        )
        mod_root = self.case / "demo-mod"
        cs = mod_root / "9.SRC" / "Patch.cs"
        cs.parent.mkdir(parents=True, exist_ok=True)
        cs.write_text(
            '[HarmonyPatch(typeof(HitCard), "Play")]\n'
            'class Patch { string k = "HIT_CARD.title"; string p = "res://scenes/ui/hit_panel.tscn"; }\n',
            encoding="utf-8",
        )
        before_mod = state_of(mod_root)
        before_snap = state_of(self.snapshot_root)

        report = compare_snapshots(self.snapshot_root, "0.114.0", "0.115.0", mod_root=mod_root)
        self.assertEqual(report.exit_code, 0)
        self.assertEqual(report.sources.changed, ["Combat/HitCard.cs"])
        self.assertEqual(report.sources.added, [])
        self.assertEqual(report.sources.removed, [])
        self.assertEqual(
            {item.label for item in report.localization.changed},
            {"eng/cards.json :: HIT_CARD.title", "zhs/cards.json :: HIT_CARD.title"},
        )
        self.assertEqual([item.path for item in report.resources.changed], ["scenes/ui/hit_panel.tscn"])
        self.assertEqual(state_of(mod_root), before_mod)
        self.assertEqual(state_of(self.snapshot_root), before_snap)

        text = render_diff(report)
        self.assertIn("筛选目标", text)
        self.assertIn("Combat/HitCard.cs", text)
        self.assertNotIn("UnrelatedEnemy.cs", text)
        self.assertNotIn("OTHER_CARD.title", text)
        self.assertNotIn("other_panel.tscn", text)
        self.assertIn("静态文本", text)

        output = self.case / "filtered.txt"
        result = self.run_cli(
            "diff", "0.114.0", "0.115.0", "--mod-root", str(mod_root), "--output", str(output)
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(output.is_file())
        self.assertIn("筛选", result.stdout)
        self.assertIn("Combat/HitCard.cs", output.read_text(encoding="utf-8"))

    def test_diff_mod_root_missing_dir_is_parameter_error(self) -> None:
        self.make_snapshot("0.114.0", {"A.cs": "class A {}\n"}, {"eng/c.json": "{}"}, "a\t1\n")
        self.make_snapshot("0.115.0", {"A.cs": "class A {}\n"}, {"eng/c.json": "{}"}, "a\t1\n")
        missing = self.case / "no-such-mod"
        result = self.run_cli("diff", "0.114.0", "0.115.0", "--mod-root", str(missing))
        self.assertEqual(result.returncode, 2)
        self.assertIn("--mod-root", result.stderr)


class PckAndVersionFixTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        WORK.mkdir(parents=True, exist_ok=True)

    def test_pck_only_accepts_format_version_3(self) -> None:
        case = WORK / self._testMethodName
        case.mkdir(parents=True, exist_ok=True)
        for bad_version in (2, 4):
            path = case / f"bad-v{bad_version}.pck"
            header = (
                b"GDPC"
                + struct.pack("<I", bad_version)
                + struct.pack("<III", 4, 5, 1)
                + struct.pack("<I", 0)
                + struct.pack("<QQ", 40, 40)
                + struct.pack("<I", 0)
            )
            path.write_bytes(header)
            with self.subTest(version=bad_version):
                with self.assertRaises(PckError) as ctx:
                    read_pck_index(path)
                self.assertIn("3", str(ctx.exception))

    def test_shared_version_core_helper(self) -> None:
        self.assertEqual(versions.parse_version_core("0.115.0"), (0, 115, 0))
        self.assertEqual(versions.parse_version_core("v0.115.0-beta.1"), (0, 115, 0))
        self.assertTrue(versions.version_at_least("0.115.0", (0, 115, 0)))
        self.assertTrue(versions.version_at_least("0.115.0-beta.1", (0, 115, 0)))
        self.assertFalse(versions.version_at_least("0.114.9", (0, 115, 0)))


class SkillStructureTests(unittest.TestCase):
    SKILL_DIR = AUTOUPDATE_DIR / "9.SRC" / "mod-auto-update"

    def test_skill_split_rules_and_manual_wording_preserved(self) -> None:
        skill_text = (self.SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
        runtime_text = (self.SKILL_DIR / "references" / "runtime-copy.md").read_text(
            encoding="utf-8"
        )
        review_text = (self.SKILL_DIR / "references" / "review-and-report.md").read_text(
            encoding="utf-8"
        )
        combined = "\n".join([skill_text, runtime_text, review_text])

        self.assertLessEqual(len(skill_text.splitlines()), 160)
        self.assertIn("references/runtime-copy.md", skill_text)
        self.assertIn("references/review-and-report.md", skill_text)
        self.assertNotIn("第零步", combined)

        # 四处用户手动修改原文必须全部保留
        for manual in (
            "不同仓库的目录和入口可能不一样",
            "工具一般只使用 Python 标准库",
            "对每个目标版本先做只读检查（以115版本为例）：",
            "还有什么需要用户实机测试确认",
        ):
            self.assertIn(manual, skill_text)

        # F-04 / F-06 / F-07 / F-08 / F-09 关键规则检查
        for required in (
            "--mod-root",
            "停止兼容上一 beta 旧版本",
            "一式三份",
            "最多 1 轮",
            "跳过（用户指定）",
            "模板 A：diff 独立只读审阅",
            "模板 B：项目整体深入只读审阅",
            "STS2-RitsuLib",
            "https://github.com/BAKAOLC/STS2-RitsuLib",
            "https://github.com/Alchyr/BaseLib-StS2",
        ):
            self.assertIn(required, combined)


if __name__ == "__main__":
    unittest.main(verbosity=2)
