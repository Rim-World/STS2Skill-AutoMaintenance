#!/usr/bin/env python3
"""AutoUpdate 初版版本差异与依赖检查工具的测试。"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path


HERE = Path(__file__).resolve().parent
AUTOUPDATE_DIR = HERE.parents[1]
MOD_ROOT = AUTOUPDATE_DIR.parent.parent
TOOL = AUTOUPDATE_DIR / "9.SRC" / "mod-auto-update" / "scripts" / "autoupdate.py"
REAL_REFERENCE = MOD_ROOT / "STS2-Reference" / "01-References" / "STS2"
DEFAULT_CONFIG = Path.home() / ".mod-auto-update" / "config.json"
WORK = HERE / "work" / f"test-diff-deps-{datetime.now():%Y%m%d-%H%M%S-%f}"

sys.dont_write_bytecode = True
sys.path.insert(0, str(TOOL.parent))

from autoupdate_lib.config import Config, ConfigError  # noqa: E402
from autoupdate_lib.dependencies import check_dependencies, render_dependency_report  # noqa: E402
from autoupdate_lib.diffing import (  # noqa: E402
    DiffBlockedError,
    compare_snapshots,
    render_diff,
    write_diff_report,
)
from autoupdate_lib.github import ApiResponse, UpstreamInfo, query_latest  # noqa: E402
from autoupdate_lib.versions import parse_semver  # noqa: E402


def real_installed_mod_dirs() -> tuple[Path, ...]:
    """本机安装目录从本地配置读取，不把用户的路径写进测试源码。"""

    try:
        return Config.load(str(DEFAULT_CONFIG)).installed_mod_dirs
    except (ConfigError, OSError):
        return ()


def state_of(base: Path) -> list[tuple[str, int, int]]:
    return [
        (path.relative_to(base).as_posix(), path.stat().st_size, path.stat().st_mtime_ns)
        for path in sorted(base.rglob("*"))
        if path.is_file()
    ]


def fake_upstream(version: str = "0.6.26") -> UpstreamInfo:
    return UpstreamInfo(
        status="ok",
        version=version,
        source_kind="release",
        source_url=f"https://github.com/example/release/v{version}",
        queried_at="2026-12-24T22:45:00+08:00",
        error=None,
    )


class VersionTests(unittest.TestCase):
    def test_semver_numeric_prerelease_and_build_order(self) -> None:
        self.assertLess(parse_semver("0.6.9"), parse_semver("0.6.26"))
        self.assertLess(parse_semver("0.6.26-beta.1"), parse_semver("0.6.26"))
        self.assertEqual(parse_semver("0.6.26+build.7"), parse_semver("0.6.26"))
        self.assertEqual(parse_semver("v0.6.26"), parse_semver("0.6.26"))
        self.assertIsNone(parse_semver("latest"))
        self.assertIsNone(parse_semver("0.6"))


class DiffTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        WORK.mkdir(parents=True, exist_ok=True)
        print(f"测试工作目录：{WORK}")

    def setUp(self) -> None:
        self.case = WORK / self._testMethodName
        self.case.mkdir(parents=True, exist_ok=True)
        self.snapshot_root = self.case / "reference"
        self.snapshot_root.mkdir()
        self.config_path = self.write_config(self.snapshot_root)

    def write_config(self, snapshot_root: Path, **extra: object) -> Path:
        snapshot_root.mkdir(parents=True, exist_ok=True)
        config = {
            "snapshot_root": str(snapshot_root),
            "game_dirs": [],
            "ilspycmd": "ilspycmd",
        }
        config.update(extra)
        path = self.case / "config.json"
        path.write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")
        return path

    def run_cli(self, *args: str, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
        command = [sys.executable, "-B", str(TOOL), "--config", str(self.config_path), *args]
        env = os.environ.copy()
        env.pop("MOD_AUTO_UPDATE_CONFIG", None)
        return subprocess.run(
            command,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=env,
            cwd=str(cwd or AUTOUPDATE_DIR),
            check=False,
        )

    def make_snapshot(
        self,
        version: str,
        *,
        sources: dict[str, str] | None = None,
        localization: dict[str, str] | None = None,
        filelist: str = "localization/eng/cards.json\t20\n",
        write_xml: bool = True,
    ) -> Path:
        directory = self.snapshot_root / f"v{version}"
        directory.mkdir(parents=True)
        (directory / "README.md").write_text(f"# 测试快照 v{version}\n", encoding="utf-8")
        assemblies = directory / "assemblies"
        assemblies.mkdir()
        (assemblies / "sts2.dll").write_bytes(b"test-dll")
        if write_xml:
            (assemblies / "sts2.xml").write_bytes(b"test-xml")
        decompiled = directory / "decompiled"
        decompiled.mkdir()
        for relative, content in (sources or {"Same.cs": "class Same {}\n"}).items():
            path = decompiled / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8", newline="\n")
        loc_root = directory / "localization"
        for relative, content in (localization or {"eng/cards.json": '{"KEEP":"same"}'}).items():
            path = loc_root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8", newline="\n")
        (directory / "filelist.txt").write_text(filelist, encoding="utf-8", newline="\n")
        return directory

    def make_rich_pair(self) -> None:
        self.make_snapshot(
            "0.114.0",
            sources={
                "Same.cs": "class Same {}\n",
                "Old.cs": "class Old {}\n",
                "Changed.cs": "class Changed { public int X = 1; }\n",
                "Sub/Gone.cs": "class Gone {}\n",
            },
            localization={
                "eng/cards.json": json.dumps(
                    {
                        "KEEP": "same",
                        "CHANGED": "old",
                        "GONE": "gone",
                        "OBJ": {"a": "1", "b": "2"},
                    },
                    ensure_ascii=False,
                ),
                "zhs/cards.json": '{"Z":"旧"}',
                "deu/removed.json": '{"OLD":"weg"}',
                "eng/notes.txt": "not a localization table",
            },
            filelist=(
                "res/same.bin\t10\n"
                "res/removed.txt\t5\n"
                "res/changed.bin\t10\n"
            ),
        )
        self.make_snapshot(
            "0.115.0",
            sources={
                "Same.cs": "class Same {}\n",
                "Changed.cs": "class Changed { public int X = 2; }\n",
                "New.cs": "class New {}\n",
                "Sub/Added.cs": "class Added {}\n",
            },
            localization={
                "eng/cards.json": json.dumps(
                    {
                        "KEEP": "same",
                        "CHANGED": "new",
                        "ADDED": "new",
                        "OBJ": {"a": "1", "c": "3"},
                    },
                    ensure_ascii=False,
                ),
                "zhs/cards.json": '{"Z":"新"}',
                "fra/new.json": '{"NEW":"bonjour"}',
                "eng/notes.txt": "not a localization table",
                "zhs/patch.txt": "ignored",
            },
            filelist=(
                "res/same.bin\t10\n"
                "res/added.txt\t7\n"
                "res/changed.bin\t20\n"
            ),
        )

    def test_diff_reports_all_categories(self) -> None:
        self.make_rich_pair()
        config = Config.load(str(self.config_path))
        report = compare_snapshots(config.snapshot_root, "0.114.0", "v0.115.0")

        self.assertEqual(report.sources.added, ["New.cs", "Sub/Added.cs"])
        self.assertEqual(report.sources.removed, ["Old.cs", "Sub/Gone.cs"])
        self.assertEqual(report.sources.changed, ["Changed.cs"])
        self.assertEqual(report.sources.unchanged, 1)

        labels = lambda items: {item.label for item in items}
        self.assertEqual(
            labels(report.localization.added),
            {
                "eng/cards.json :: ADDED",
                "eng/cards.json :: OBJ.c",
                "fra/new.json :: NEW",
            },
        )
        self.assertEqual(
            labels(report.localization.removed),
            {
                "eng/cards.json :: GONE",
                "eng/cards.json :: OBJ.b",
                "deu/removed.json :: OLD",
            },
        )
        self.assertEqual(
            labels(report.localization.changed),
            {"eng/cards.json :: CHANGED", "zhs/cards.json :: Z"},
        )
        self.assertEqual(report.localization.ignored_non_json_files, 2)

        self.assertEqual(report.resources.added, ["res/added.txt"])
        self.assertEqual(report.resources.removed, ["res/removed.txt"])
        self.assertEqual(
            [(item.path, item.old_bytes, item.new_bytes) for item in report.resources.changed],
            [("res/changed.bin", 10, 20)],
        )
        self.assertEqual(report.resources.unchanged, 1)
        self.assertEqual(report.exit_code, 0)

        text = render_diff(report)
        for expected in (
            "0.114.0",
            "0.115.0",
            "Sub/Added.cs",
            "eng/cards.json :: ADDED",
            "res/changed.bin",
            "10",
            "20",
        ):
            self.assertIn(expected, text)

    def test_diff_cli_outputs_full_report(self) -> None:
        self.make_rich_pair()
        result = self.run_cli("diff", "0.114.0", "0.115.0")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("版本差异报告", result.stdout)
        self.assertIn("eng/cards.json :: ADDED", result.stdout)
        self.assertIn("Sub/Gone.cs", result.stdout)
        self.assertIn("res/added.txt", result.stdout)

    def test_diff_malformed_localization_and_filelist_are_errors(self) -> None:
        self.make_snapshot(
            "0.114.0",
            localization={"eng/bad.json": "{not json", "eng/ok.json": '{"A":"1"}'},
            filelist=(
                "res/ok.bin\t10\n"
                "res/dup.bin\t10\n"
                "res/dup.bin\t11\n"
                "not a valid line\n"
            ),
        )
        self.make_snapshot(
            "0.115.0",
            localization={"eng/bad.json": '{"A":"1"}', "eng/ok.json": '{"A":"2"}'},
            filelist="res/ok.bin\t10\n",
        )
        report = compare_snapshots(self.snapshot_root, "0.114.0", "0.115.0")
        self.assertTrue(any("eng/bad.json" in item for item in report.errors))
        self.assertGreaterEqual(
            len([item for item in report.errors if "filelist.txt" in item]), 2
        )
        self.assertEqual(report.exit_code, 4)
        result = self.run_cli("diff", "0.114.0", "0.115.0")
        self.assertEqual(result.returncode, 4, result.stderr)
        self.assertIn("eng/bad.json", result.stdout)
        self.assertIn("filelist.txt", result.stdout)

    def test_diff_incomplete_snapshot_is_blocked_and_writes_nothing(self) -> None:
        self.make_snapshot("0.114.0")
        self.make_snapshot("0.115.0", write_xml=False)
        output = self.case / "should-not-exist.txt"
        with self.assertRaises(DiffBlockedError):
            compare_snapshots(self.snapshot_root, "0.114.0", "0.115.0")
        result = self.run_cli("diff", "0.114.0", "0.115.0", "--output", str(output))
        self.assertEqual(result.returncode, 3, result.stderr)
        self.assertIn("未通过", result.stderr)
        self.assertFalse(output.exists())

    def test_diff_same_version_succeeds_with_zero_counts(self) -> None:
        self.make_snapshot(
            "0.115.0",
            localization={"eng/cards.json": '{"A":"1"}'},
            filelist="res/one.bin\t10\n",
        )
        report = compare_snapshots(self.snapshot_root, "0.115.0", "0.115.0")
        self.assertEqual(report.sources.added + report.sources.removed + report.sources.changed, [])
        self.assertEqual(
            report.localization.added + report.localization.removed + report.localization.changed,
            [],
        )
        self.assertEqual(report.resources.added + report.resources.removed, [])
        self.assertEqual(report.resources.changed, [])
        self.assertEqual(report.exit_code, 0)
        result = self.run_cli("diff", "0.115.0", "0.115.0")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_diff_output_writes_new_file_and_stdout_is_summary(self) -> None:
        self.make_rich_pair()
        output = self.case / "diff-report.txt"
        result = self.run_cli("diff", "0.114.0", "0.115.0", "--output", str(output))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(output.is_file())
        text = output.read_text(encoding="utf-8")
        self.assertIn("eng/cards.json :: ADDED", text)
        self.assertIn("Sub/Gone.cs", text)
        self.assertIn("完整报告", result.stdout)
        self.assertNotIn("Sub/Gone.cs", result.stdout)

    def test_diff_output_refuses_existing_parentless_and_snapshot_paths(self) -> None:
        self.make_rich_pair()
        existing = self.case / "existing.txt"
        existing.write_text("keep", encoding="utf-8")
        inside = self.snapshot_root / "new-report.txt"
        missing_parent = self.case / "missing" / "report.txt"
        for output in (existing, inside, missing_parent):
            with self.subTest(output=str(output)):
                result = self.run_cli("diff", "0.114.0", "0.115.0", "--output", str(output))
                self.assertEqual(result.returncode, 2, result.stderr)
        self.assertEqual(existing.read_text(encoding="utf-8"), "keep")
        self.assertFalse(inside.exists())
        self.assertFalse(missing_parent.exists())
        self.assertFalse(missing_parent.parent.exists())

    def test_diff_does_not_modify_snapshots(self) -> None:
        self.make_rich_pair()
        before = state_of(self.snapshot_root)
        report = compare_snapshots(self.snapshot_root, "0.114.0", "0.115.0")
        output = self.case / "report.txt"
        write_diff_report(report, output)
        self.assertEqual(state_of(self.snapshot_root), before)
        self.assertTrue(output.is_file())

    def test_diff_invalid_version_is_parameter_error(self) -> None:
        result = self.run_cli("diff", "../0.115.0", "0.115.0")
        self.assertEqual(result.returncode, 2)
        self.assertIn("版本号格式不合法", result.stderr)


class FakeLookup:
    def __init__(self, mapping: dict[str, UpstreamInfo]):
        self.mapping = mapping
        self.calls: list[str] = []

    def __call__(self, repo: str):
        self.calls.append(repo)
        response = self.mapping.get(repo)
        if response is None:
            return UpstreamInfo(
                status="unknown",
                version=None,
                source_kind=None,
                source_url=None,
                queried_at="2026-12-24T22:45:00+08:00",
                error="测试没有配置这个仓库的返回值",
            )
        return response


class DependencyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        WORK.mkdir(parents=True, exist_ok=True)
        print(f"测试工作目录：{WORK}")

    def setUp(self) -> None:
        self.case = WORK / self._testMethodName
        self.case.mkdir(parents=True, exist_ok=True)
        self.snapshot_root = self.case / "reference"
        self.snapshot_root.mkdir()
        self.target = self.case / "target"
        self.target.mkdir()

    def write_config(
        self, installed_mod_dirs: list[Path] | str | None = None, **extra: object
    ) -> Path:
        config = {
            "snapshot_root": str(self.snapshot_root),
            "game_dirs": [],
            "ilspycmd": "ilspycmd",
        }
        if installed_mod_dirs is not None:
            if isinstance(installed_mod_dirs, str):
                config["installed_mod_dirs"] = installed_mod_dirs
            else:
                config["installed_mod_dirs"] = [str(item) for item in installed_mod_dirs]
        config.update(extra)
        path = self.case / "config.json"
        path.write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")
        return path

    def load_config(self, installed_mod_dirs: list[Path] | None = None) -> Config:
        return Config.load(str(self.write_config(installed_mod_dirs)))

    def run_cli(
        self,
        *args: str,
        cwd: Path | None = None,
        config_path: Path | None = None,
    ) -> subprocess.CompletedProcess[str]:
        command = [
            sys.executable,
            "-B",
            str(TOOL),
            "--config",
            str(config_path or self.case / "config.json"),
            *args,
        ]
        env = os.environ.copy()
        env.pop("MOD_AUTO_UPDATE_CONFIG", None)
        return subprocess.run(
            command,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=env,
            cwd=str(cwd or AUTOUPDATE_DIR),
            check=False,
        )

    def write_manifest(
        self,
        root: Path,
        *,
        relative: str = "9.SRC/mod_manifest.json",
        mod_id: str = "DemoMod",
        version: str = "1.0.0",
        dependencies: list[dict] | None = None,
    ) -> Path:
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        data = {
            "id": mod_id,
            "name": mod_id,
            "version": version,
            "has_dll": True,
            "has_pck": False,
            "min_game_version": "0.115.0",
            "dependencies": dependencies if dependencies is not None else [],
        }
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        return path

    def write_installed(
        self,
        root: Path,
        package: str,
        *,
        relative: str,
        version: str = "0.6.26",
        mod_id: str = "STS2-RitsuLib",
    ) -> Path:
        path = root / package / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        data = {
            "id": mod_id,
            "name": mod_id,
            "version": version,
            "has_dll": True,
            "dependencies": [],
        }
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        return path

    def write_csproj(self, relative: str = "9.SRC/Demo/Demo.csproj", content: str | None = None) -> Path:
        path = self.target / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        if content is None:
            content = (
                '<Project Sdk="Microsoft.NET.Sdk">\n'
                "  <PropertyGroup>\n"
                "    <RitsuLibCompatTarget Condition=\"'$(RitsuLibCompatTarget)' == ''\">0.114.0</RitsuLibCompatTarget>\n"
                "  </PropertyGroup>\n"
                "  <ItemGroup>\n"
                '    <PackageReference Include="STS2.RitsuLib.Compat.0.111.0" Version="0.6.19" />\n'
                '    <PackageReference Include="Krafs.Publicizer" Version="2.2.0" PrivateAssets="all" />\n'
                '    <PackageReference Include="Mystery.Runtime" Version="1.2.3" />\n'
                '    <Reference Include="STS2-RitsuLib" HintPath="$(RitsuLibDeployRoot)\\compat\\$(RitsuLibCompatTarget)\\STS2-RitsuLib.dll" Private="false" />\n'
                '    <Reference Include="sts2" HintPath="$(Sts2DataDir)\\sts2.dll" />\n'
                '    <Reference Include="GodotSharp" HintPath="$(Sts2DataDir)\\GodotSharp.dll" />\n'
                "  </ItemGroup>\n"
                "</Project>\n"
            )
        path.write_text(content, encoding="utf-8")
        return path

    def test_config_optional_installed_mod_dirs(self) -> None:
        config_without = self.load_config()
        self.assertEqual(config_without.installed_mod_dirs, ())
        installed = self.case / "installed"
        installed.mkdir()
        config = self.load_config([installed])
        self.assertEqual(config.installed_mod_dirs, (installed.resolve(),))
        bad = self.write_config(installed_mod_dirs="not-a-list")
        with self.assertRaises(ConfigError):
            Config.load(str(bad))
        result = self.run_cli("deps", "check", "--root", str(self.target), config_path=bad)
        self.assertEqual(result.returncode, 2)
        self.assertIn("installed_mod_dirs", result.stderr)

    def test_manifest_project_local_and_upstream_facts(self) -> None:
        self.write_manifest(
            self.target,
            dependencies=[{"id": "STS2-RitsuLib", "min_version": "0.6.24"}],
        )
        self.write_csproj()
        installed = self.case / "installed"
        manifest_path = self.write_installed(
            installed,
            "3747602295",
            relative="nested/Manifest.json",
            version="0.6.25",
        )
        missing = self.case / "missing-install-root"
        config = self.load_config([installed, missing])
        lookup = FakeLookup({"BAKAOLC/STS2-RitsuLib": fake_upstream("0.6.26")})
        report = check_dependencies(self.target, config, upstream_lookup=lookup)

        self.assertEqual(report.exit_code, 0)
        self.assertEqual(report.errors, [])
        self.assertEqual(report.manifests[0].mod_id, "DemoMod")
        self.assertIn("9.SRC/Demo/Demo.csproj", report.projects)
        self.assertTrue(any(str(missing) in note for note in report.notes))
        self.assertTrue(any("Krafs.Publicizer" in note for note in report.notes))
        self.assertTrue(any("Mystery.Runtime" in note for note in report.notes))
        self.assertEqual(lookup.calls, ["BAKAOLC/STS2-RitsuLib"])

        self.assertEqual([item.id for item in report.dependencies], ["STS2-RitsuLib"])
        item = report.dependencies[0]
        self.assertEqual(item.github_repo, "BAKAOLC/STS2-RitsuLib")
        self.assertEqual(item.status, "update_available")
        self.assertEqual([entry.value for entry in item.declared_minima], ["0.6.24"])
        packages = [ref for ref in item.compile_refs if ref.kind == "package"]
        assemblies = [ref for ref in item.compile_refs if ref.kind == "assembly"]
        self.assertEqual(len(packages), 1)
        self.assertEqual(packages[0].name, "STS2.RitsuLib.Compat.0.111.0")
        self.assertEqual(packages[0].version, "0.6.19")
        self.assertEqual(len(assemblies), 1)
        self.assertEqual(assemblies[0].name, "STS2-RitsuLib")
        self.assertEqual(assemblies[0].compat_target, "0.114.0")
        self.assertIn("STS2-RitsuLib.dll", assemblies[0].hint_path)
        self.assertEqual(len(item.local_installations), 1)
        local = item.local_installations[0]
        self.assertEqual(local.value, "0.6.25")
        self.assertEqual(local.manifest_path.resolve(), manifest_path.resolve())
        self.assertEqual(local.install_dir.name, "3747602295")
        self.assertEqual(item.upstream.status, "ok")
        self.assertEqual(item.upstream.version, "0.6.26")
        self.assertEqual(item.upstream.source_kind, "release")

        text = render_dependency_report(report)
        for expected in (
            "依赖检查",
            "有可用更新",
            "0.6.24",
            "0.6.25",
            "0.6.26",
            "STS2.RitsuLib.Compat.0.111.0",
            "0.114.0",
            "BAKAOLC/STS2-RitsuLib",
            "https://github.com/example/release/v0.6.26",
            "不判断",
        ):
            self.assertIn(expected, text)

    def test_status_current(self) -> None:
        self.write_manifest(
            self.target,
            dependencies=[{"id": "STS2-RitsuLib", "min_version": "0.6.26"}],
        )
        installed = self.case / "installed"
        self.write_installed(installed, "r", relative="mod_manifest.json", version="0.6.26")
        config = self.load_config([installed])
        lookup = FakeLookup({"BAKAOLC/STS2-RitsuLib": fake_upstream("0.6.26")})
        report = check_dependencies(self.target, config, upstream_lookup=lookup)
        self.assertEqual(report.dependencies[0].status, "current")
        self.assertEqual(report.exit_code, 0)
        self.assertIn("已是最新", render_dependency_report(report))

    def test_baselib_compile_reference_and_registry_alias(self) -> None:
        self.write_manifest(self.target)
        self.write_csproj(
            relative="9.SRC/Demo/Demo.csproj",
            content=(
                '<Project Sdk="Microsoft.NET.Sdk">\n'
                "  <ItemGroup>\n"
                '    <PackageReference Include="BaseLib" Version="3.4.8" />\n'
                '    <Reference Include="BaseLib" HintPath="$(BaseLibRoot)\\BaseLib.dll" />\n'
                "  </ItemGroup>\n"
                "</Project>\n"
            ),
        )
        installed = self.case / "installed"
        self.write_installed(
            installed,
            "base-lib",
            relative="BaseLib.json",
            version="3.4.10",
            mod_id="BaseLib",
        )
        config = self.load_config([installed])
        lookup = FakeLookup({"Alchyr/BaseLib-StS2": fake_upstream("3.4.10")})
        report = check_dependencies(self.target, config, upstream_lookup=lookup)
        self.assertEqual(lookup.calls, ["Alchyr/BaseLib-StS2"])
        self.assertEqual([item.id for item in report.dependencies], ["BaseLib"])
        item = report.dependencies[0]
        self.assertEqual(item.status, "current")
        self.assertEqual(
            sorted(ref.kind for ref in item.compile_refs), ["assembly", "package"]
        )
        self.assertEqual(report.exit_code, 0)

    def test_any_local_below_min_is_blocked_and_all_copies_kept(self) -> None:
        self.write_manifest(
            self.target,
            dependencies=[{"id": "STS2-RitsuLib", "min_version": "0.6.24"}],
        )
        old_root = self.case / "installed-old"
        new_root = self.case / "installed-new"
        self.write_installed(old_root, "a", relative="mod_manifest.json", version="0.6.20")
        self.write_installed(new_root, "b", relative="mod_manifest.json", version="0.6.26")
        config = self.load_config([old_root, new_root])
        lookup = FakeLookup({"BAKAOLC/STS2-RitsuLib": fake_upstream("0.6.26")})
        report = check_dependencies(self.target, config, upstream_lookup=lookup)
        item = report.dependencies[0]
        self.assertEqual(item.status, "blocked")
        self.assertEqual(sorted(entry.value for entry in item.local_installations), ["0.6.20", "0.6.26"])
        self.assertEqual(report.exit_code, 4)
        text = render_dependency_report(report)
        self.assertIn("本机版本不满足", text)
        self.assertIn("0.6.20", text)

    def test_unknown_query_failure_and_unregistered_dependency(self) -> None:
        self.write_manifest(
            self.target,
            dependencies=[
                {"id": "STS2-RitsuLib", "min_version": "0.6.24"},
                {"id": "UnregisteredLib", "min_version": "1.0.0"},
            ],
        )
        installed = self.case / "installed"
        self.write_installed(installed, "r", relative="mod_manifest.json", version="0.6.26")
        config = self.load_config([installed])
        lookup = FakeLookup(
            {
                "BAKAOLC/STS2-RitsuLib": UpstreamInfo(
                    status="unknown",
                    version=None,
                    source_kind=None,
                    source_url=None,
                    queried_at="2026-12-24T22:45:00+08:00",
                    error="HTTP 403: GitHub API rate limit exceeded",
                )
            }
        )
        report = check_dependencies(self.target, config, upstream_lookup=lookup)
        by_id = {item.id: item for item in report.dependencies}
        ritsu = by_id["STS2-RitsuLib"]
        self.assertEqual(ritsu.status, "unknown")
        self.assertEqual(ritsu.upstream.status, "unknown")
        self.assertIn("rate limit", ritsu.upstream.error)
        unknown = by_id["UnregisteredLib"]
        self.assertIsNone(unknown.github_repo)
        self.assertEqual(unknown.status, "unknown")
        self.assertEqual(lookup.calls, ["BAKAOLC/STS2-RitsuLib"])
        self.assertEqual(report.exit_code, 4)
        text = render_dependency_report(report)
        self.assertIn("查询失败", text)
        self.assertIn("未登记", text)
        unknown_section = text.split("## UnregisteredLib", 1)[1].split("\n\n总体结论", 1)[0]
        self.assertIn("状态：无法完整判断（unknown）", unknown_section)
        self.assertNotIn("状态：已是最新", unknown_section)

    def test_invalid_versions_are_unknown_not_crash(self) -> None:
        self.write_manifest(
            self.target,
            dependencies=[{"id": "STS2-RitsuLib", "min_version": "latest"}],
        )
        installed = self.case / "installed"
        self.write_installed(installed, "r", relative="mod_manifest.json", version="x.y.z")
        config = self.load_config([installed])
        lookup = FakeLookup({"BAKAOLC/STS2-RitsuLib": fake_upstream("0.6.26")})
        report = check_dependencies(self.target, config, upstream_lookup=lookup)
        item = report.dependencies[0]
        self.assertEqual(item.status, "unknown")
        self.assertEqual(item.declared_minima[0].value, "latest")
        self.assertEqual(item.local_installations[0].value, "x.y.z")
        self.assertEqual(report.exit_code, 4)

    def test_no_dependencies_is_success_and_does_not_query_upstream(self) -> None:
        self.write_manifest(self.target)
        self.write_csproj(
            relative="9.SRC/Demo/Demo.csproj",
            content=(
                '<Project Sdk="Microsoft.NET.Sdk">\n'
                "  <ItemGroup>\n"
                '    <Reference Include="sts2" HintPath="$(Sts2DataDir)\\sts2.dll" />\n'
                '    <Reference Include="0Harmony" HintPath="$(Sts2DataDir)\\0Harmony.dll" />\n'
                "  </ItemGroup>\n"
                "</Project>\n"
            ),
        )
        config = self.load_config([])
        lookup = FakeLookup({})
        report = check_dependencies(self.target, config, upstream_lookup=lookup)
        self.assertEqual(report.dependencies, [])
        self.assertEqual(report.exit_code, 0)
        self.assertEqual(lookup.calls, [])
        self.write_config([])
        self.assertEqual(self.run_cli("deps", "check", "--root", str(self.target)).returncode, 0)
        result = self.run_cli("deps", "check", cwd=self.target)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("未发现", result.stdout)

    def test_missing_root_and_missing_manifest_are_blocked(self) -> None:
        config = self.write_config([])
        missing = self.case / "does-not-exist"
        result = self.run_cli("deps", "check", "--root", str(missing), config_path=config)
        self.assertEqual(result.returncode, 3, result.stderr)
        empty = self.case / "empty"
        empty.mkdir()
        result = self.run_cli("deps", "check", "--root", str(empty), config_path=config)
        self.assertEqual(result.returncode, 3, result.stderr)
        self.assertIn("清单", result.stderr)

    def test_malformed_csproj_is_recorded_and_other_project_continues(self) -> None:
        self.write_manifest(
            self.target,
            dependencies=[{"id": "STS2-RitsuLib", "min_version": "0.6.24"}],
        )
        self.write_csproj()
        self.write_csproj(
            relative="9.SRC/Broken/Broken.csproj",
            content="<Project><ItemGroup><PackageReference",
        )
        installed = self.case / "installed"
        self.write_installed(installed, "r", relative="mod_manifest.json", version="0.6.26")
        config = self.load_config([installed])
        lookup = FakeLookup({"BAKAOLC/STS2-RitsuLib": fake_upstream("0.6.26")})
        report = check_dependencies(self.target, config, upstream_lookup=lookup)
        self.assertTrue(any("Broken.csproj" in item for item in report.errors))
        self.assertEqual(report.dependencies[0].status, "current")
        self.assertEqual(report.exit_code, 4)
        self.assertIn("9.SRC/Demo/Demo.csproj", report.projects)

    def test_dependency_check_is_read_only(self) -> None:
        self.write_manifest(
            self.target,
            dependencies=[{"id": "STS2-RitsuLib", "min_version": "0.6.24"}],
        )
        self.write_csproj()
        installed = self.case / "installed"
        self.write_installed(installed, "r", relative="mod_manifest.json", version="0.6.26")
        config_path = self.write_config([installed])
        before = (state_of(self.target), state_of(installed), state_of(self.case / "reference"))
        config = Config.load(str(config_path))
        lookup = FakeLookup({"BAKAOLC/STS2-RitsuLib": fake_upstream("0.6.26")})
        report = check_dependencies(self.target, config, upstream_lookup=lookup)
        render_dependency_report(report)
        after = (state_of(self.target), state_of(installed), state_of(self.case / "reference"))
        self.assertEqual(before, after)

    @unittest.skipUnless(
        (MOD_ROOT / "STS2Mod-角色mod屏蔽").is_dir()
        and real_installed_mod_dirs(),
        "本机没有真实活跃 mod 或已配置的本机安装目录",
    )
    def test_real_mod_reads_ritsu_facts(self) -> None:
        mod = MOD_ROOT / "STS2Mod-角色mod屏蔽"
        config = self.load_config(list(real_installed_mod_dirs()))
        lookup = FakeLookup({"BAKAOLC/STS2-RitsuLib": fake_upstream("0.6.26")})
        before = state_of(mod / "9.SRC")
        report = check_dependencies(mod, config, upstream_lookup=lookup)
        self.assertEqual(report.manifests[0].mod_id, "CharacterModIsolation")
        self.assertEqual(report.exit_code, 0)
        item = next(dep for dep in report.dependencies if dep.id == "STS2-RitsuLib")
        self.assertEqual(item.status, "current")
        self.assertEqual(item.declared_minima[0].value, "0.6.23")
        self.assertTrue(any(ref.compat_target == "0.111.0" for ref in item.compile_refs))
        self.assertTrue(item.local_installations)
        self.assertTrue(
            all(
                entry.parsed is not None and entry.parsed >= item.declared_minima[0].parsed
                for entry in item.local_installations
            )
        )
        self.assertEqual(state_of(mod / "9.SRC"), before)

    def test_render_lists_all_facts_and_limitation(self) -> None:
        self.write_manifest(
            self.target,
            dependencies=[{"id": "STS2-RitsuLib", "min_version": "0.6.24"}],
        )
        self.write_csproj()
        installed = self.case / "installed"
        self.write_installed(installed, "r", relative="mod_manifest.json", version="0.6.26")
        config = self.load_config([installed])
        lookup = FakeLookup({"BAKAOLC/STS2-RitsuLib": fake_upstream("0.6.26")})
        report = check_dependencies(self.target, config, upstream_lookup=lookup)
        text = render_dependency_report(report)
        for expected in (
            str(self.target),
            "DemoMod",
            "清单声明",
            "工程引用",
            "本机安装",
            "上游版本",
            "查询时间",
            "下一步",
            "本工具只汇总事实",
        ):
            self.assertIn(expected, text)


class GitHubTests(unittest.TestCase):
    NOW = datetime(2026, 12, 24, 22, 45, tzinfo=timezone(timedelta(hours=8)))

    class FakeApi:
        def __init__(self, responses: dict[str, ApiResponse]):
            self.responses = responses
            self.endpoints: list[str] = []

        def get_json(self, endpoint: str) -> ApiResponse:
            self.endpoints.append(endpoint)
            return self.responses[endpoint]

    def test_release_is_preferred(self) -> None:
        api = self.FakeApi(
            {
                "repos/owner/repo/releases/latest": ApiResponse(
                    {
                        "tag_name": "v0.6.26",
                        "html_url": "https://github.com/owner/repo/releases/tag/v0.6.26",
                    },
                    200,
                    None,
                )
            }
        )
        result = query_latest("owner/repo", api=api, now=self.NOW)
        self.assertEqual(result.status, "ok")
        self.assertEqual(result.version, "0.6.26")
        self.assertEqual(result.source_kind, "release")
        self.assertEqual(result.source_url, "https://github.com/owner/repo/releases/tag/v0.6.26")
        self.assertEqual(result.queried_at, "2026-12-24T22:45:00+08:00")
        self.assertEqual(api.endpoints, ["repos/owner/repo/releases/latest"])

    def test_no_release_falls_back_to_highest_semver_tag(self) -> None:
        api = self.FakeApi(
            {
                "repos/owner/repo/releases/latest": ApiResponse(None, 404, "HTTP 404: Not Found"),
                "repos/owner/repo/tags?per_page=100": ApiResponse(
                    [
                        {"name": "v0.6.9"},
                        {"name": "v0.6.26-beta.1"},
                        {"name": "v0.6.26"},
                        {"name": "nightly"},
                    ],
                    200,
                    None,
                ),
            }
        )
        result = query_latest("owner/repo", api=api, now=self.NOW)
        self.assertEqual(result.status, "ok")
        self.assertEqual(result.version, "0.6.26")
        self.assertEqual(result.source_kind, "tag")
        self.assertIn("/tree/v0.6.26", result.source_url)
        self.assertEqual(
            api.endpoints,
            ["repos/owner/repo/releases/latest", "repos/owner/repo/tags?per_page=100"],
        )

    def test_non_404_api_failure_is_unknown_without_tag_fallback(self) -> None:
        api = self.FakeApi(
            {
                "repos/owner/repo/releases/latest": ApiResponse(
                    None, 403, "HTTP 403: rate limit exceeded"
                )
            }
        )
        result = query_latest("owner/repo", api=api, now=self.NOW)
        self.assertEqual(result.status, "unknown")
        self.assertIsNone(result.version)
        self.assertIn("rate limit", result.error)
        self.assertEqual(api.endpoints, ["repos/owner/repo/releases/latest"])

    def test_empty_or_invalid_tags_are_unknown(self) -> None:
        for tags in ([], [{"name": "nightly"}, {"name": "dev"}]):
            with self.subTest(tags=tags):
                api = self.FakeApi(
                    {
                        "repos/owner/repo/releases/latest": ApiResponse(None, 404, "HTTP 404"),
                        "repos/owner/repo/tags?per_page=100": ApiResponse(tags, 200, None),
                    }
                )
                result = query_latest("owner/repo", api=api, now=self.NOW)
                self.assertEqual(result.status, "unknown")
                self.assertIsNotNone(result.error)

    def test_invalid_release_tag_is_unknown(self) -> None:
        api = self.FakeApi(
            {
                "repos/owner/repo/releases/latest": ApiResponse(
                    {"tag_name": "latest", "html_url": "https://example.invalid/latest"},
                    200,
                    None,
                )
            }
        )
        result = query_latest("owner/repo", api=api, now=self.NOW)
        self.assertEqual(result.status, "unknown")
        self.assertIn("SemVer", result.error)
        self.assertEqual(api.endpoints, ["repos/owner/repo/releases/latest"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
