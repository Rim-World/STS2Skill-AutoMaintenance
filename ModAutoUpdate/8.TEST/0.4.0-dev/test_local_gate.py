"""本地 pre-commit 门禁的行为测试。"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from io import BytesIO
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
GATE_DIR = ROOT / "8.TEST" / "CI-CD"
GATE = GATE_DIR / "gate.py"
BASE_STUB = '#!/usr/bin/env python3\nprint("autoupdate test")\n'
PYLINT_CONFIG = (
    "[MAIN]\n"
    "persistent = no\n"
    "\n"
    "[MESSAGES CONTROL]\n"
    "disable = all\n"
    "enable = E,W,C0303,C0304\n"
)


class LocalGateTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="autoupdate-gate-test-")
        self.addCleanup(self._tmp.cleanup)
        self.repo = Path(self._tmp.name)
        self.env = os.environ.copy()
        self.env["PYTHONDONTWRITEBYTECODE"] = "1"
        self.env["PYTHONUTF8"] = "1"
        self.git("init", "-q")
        self.git("config", "core.autocrlf", "false")
        self.git("config", "user.name", "Gate Test")
        self.git("config", "user.email", "gate@example.invalid")
        self.write("README.md", "# Test\n")
        self.write(".gitignore", "ignored.txt\n")
        self.write(".pylintrc", PYLINT_CONFIG)
        self.write("ModAutoUpdate/9.SRC/mod-auto-update/scripts/autoupdate.py", BASE_STUB)
        self.git(
            "add",
            "--",
            "README.md",
            ".gitignore",
            ".pylintrc",
            "ModAutoUpdate/9.SRC/mod-auto-update/scripts/autoupdate.py",
        )
        self.git("commit", "-q", "-m", "baseline")

    def git(self, *args: str) -> subprocess.CompletedProcess[str]:
        cp = subprocess.run(
            ["git", *args],
            cwd=self.repo,
            env=self.env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=60,
            check=False,
        )
        if cp.returncode != 0:
            self.fail(
                f"git {' '.join(args)} failed ({cp.returncode}):\n{cp.stdout}\n{cp.stderr}"
            )
        return cp

    def write(self, relpath: str, content: str) -> Path:
        path = self.repo / relpath
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content.encode("utf-8"))
        return path

    def write_zip(self, relpath: str, members: dict[str, str]) -> Path:
        path = self.repo / relpath
        path.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(path, "w") as archive:
            for name, content in members.items():
                archive.writestr(name, content.encode("utf-8"))
        return path

    def stage(self, *relpaths: str) -> None:
        self.git("add", "--", *relpaths)

    def gate(self) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, "-B", str(GATE)],
            cwd=self.repo,
            env=self.env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=60,
            check=False,
        )

    @staticmethod
    def combined(cp: subprocess.CompletedProcess[str]) -> str:
        return cp.stdout + cp.stderr

    def hook_commit(self, message: str) -> subprocess.CompletedProcess[str]:
        hook_path = GATE_DIR.as_posix()
        return subprocess.run(
            [
                "git",
                "-c",
                f"core.hooksPath={hook_path}",
                "commit",
                "-m",
                message,
            ],
            cwd=self.repo,
            env=self.env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=60,
            check=False,
        )

    def test_docs_only_uses_fast_mode(self) -> None:
        self.write("README.md", "# Test\n\n示例路径：`C:/Users/you/work`。\n")
        self.stage("README.md")
        cp = self.gate()
        out = self.combined(cp)
        self.assertEqual(cp.returncode, 0, out)
        self.assertIn("快速模式", out)
        self.assertNotIn("全套模式", out)
        self.assertIn("隐私检查", out)

    def test_mixed_change_uses_full_mode(self) -> None:
        self.write("README.md", "# Test\n\n说明。\n")
        self.write("tools/hello.py", 'print("ok")\n')
        self.stage("README.md", "tools/hello.py")
        cp = self.gate()
        out = self.combined(cp)
        self.assertEqual(cp.returncode, 0, out)
        self.assertIn("全套模式", out)
        self.assertIn("Pylint", out)
        self.assertIn("JSON 解析", out)
        self.assertIn("命令行冒烟", out)

    def test_gitignore_change_uses_full_mode(self) -> None:
        self.write(".gitignore", "ignored.txt\n*.log\n")
        self.stage(".gitignore")
        cp = self.gate()
        out = self.combined(cp)
        self.assertEqual(cp.returncode, 0, out)
        self.assertIn("全套模式", out)

    def test_no_staged_changes_is_skipped(self) -> None:
        cp = self.gate()
        out = self.combined(cp)
        self.assertEqual(cp.returncode, 0, out)
        self.assertIn("没有暂存的改动", out)

    def test_local_path_secret_and_private_key_are_blocked(self) -> None:
        fixture = (
            "# Test\n"
            "路径：C:/Users/"
            + "Alice"
            + "/work/file.txt\n"
            + 'password = "'
            + "S3cr3tValue!"
            + '"\n'
            + "-----BEGIN "
            + "PRIVATE KEY-----\n"
        )
        self.write("README.md", fixture)
        self.stage("README.md")
        cp = self.gate()
        out = self.combined(cp)
        self.assertEqual(cp.returncode, 1, out)
        self.assertIn("本地用户目录", out)
        self.assertIn("密钥或口令样式", out)
        self.assertIn("私钥标记", out)
        self.assertIn("README.md:2", out)
        self.assertIn("README.md:3", out)
        self.assertNotIn("S3cr3tValue!", out)

    def test_placeholder_user_path_is_allowed(self) -> None:
        self.write(
            "README.md",
            "# Test\n\n占位路径 `C:/Users/you/work` 与 `%USERPROFILE%/secret`。\n",
        )
        self.stage("README.md")
        cp = self.gate()
        out = self.combined(cp)
        self.assertEqual(cp.returncode, 0, out)

    def test_existing_text_profile_path_is_blocked_on_unrelated_change(self) -> None:
        self.write(
            "docs/legacy.md",
            "# 历史记录\n\n旧路径：C:/Users/"
            + "Alice"
            + "/work/file.txt\n",
        )
        self.git("add", "--", "docs/legacy.md")
        self.git("commit", "-q", "-m", "legacy path baseline")
        self.write("README.md", "# Test\n\n只修改说明。\n")
        self.stage("README.md")
        cp = self.gate()
        out = self.combined(cp)
        self.assertEqual(cp.returncode, 1, out)
        self.assertIn("全量内容", out)
        self.assertIn("docs/legacy.md", out)
        self.assertIn("本地用户目录", out)
        self.assertIn("docs/legacy.md:3", out)

    def test_existing_zip_member_profile_path_is_blocked(self) -> None:
        self.write_zip(
            "10.OUTPUT/legacy.zip",
            {"pkg/SKILL.md": "示例：C:/Users/" + "Alice" + "/work\n"},
        )
        self.git("add", "--", "10.OUTPUT/legacy.zip")
        self.git("commit", "-q", "-m", "legacy zip baseline")
        self.write("README.md", "# Test\n\n只修改说明。\n")
        self.stage("README.md")
        cp = self.gate()
        out = self.combined(cp)
        self.assertEqual(cp.returncode, 1, out)
        self.assertIn("10.OUTPUT/legacy.zip!pkg/SKILL.md:1", out)
        self.assertIn("本地用户目录", out)

    def test_zip_member_placeholder_path_is_allowed(self) -> None:
        self.write_zip(
            "10.OUTPUT/public.zip",
            {
                "pkg/SKILL.md": (
                    "占位路径：C:/Users/<user>/work 与 %USERPROFILE%/work\n"
                )
            },
        )
        self.stage("10.OUTPUT/public.zip")
        cp = self.gate()
        out = self.combined(cp)
        self.assertEqual(cp.returncode, 0, out)
        self.assertIn("全量内容", out)

    def test_unreadable_zip_is_blocked(self) -> None:
        path = self.repo / "10.OUTPUT" / "broken.zip"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(BytesIO(b"not a zip").getvalue())
        self.stage("10.OUTPUT/broken.zip")
        cp = self.gate()
        out = self.combined(cp)
        self.assertEqual(cp.returncode, 1, out)
        self.assertIn("无法扫描压缩包", out)
        self.assertIn("10.OUTPUT/broken.zip", out)

    def test_forbidden_privacy_paths_are_blocked(self) -> None:
        self.write(".env", "A=1\n")
        self.write("PRIVACY/secret.md", "# private\n")
        self.write(".DS_Store", "trace\n")
        self.write("memory.raw", "dump\n")
        self.stage(".env", "PRIVACY/secret.md", ".DS_Store", "memory.raw")
        cp = self.gate()
        out = self.combined(cp)
        self.assertEqual(cp.returncode, 1, out)
        for path in (".env", "PRIVACY/secret.md", ".DS_Store", "memory.raw"):
            self.assertIn(path, out)
        self.assertIn("禁止提交路径", out)

    def test_valid_links_and_code_blocks_pass(self) -> None:
        self.write(
            "README.md",
            "# Test\n\n"
            "[文档](docs/a.md#section)\n"
            "[目录](docs/)\n"
            "![图](docs/pic.png)\n"
            "[自身](#test)\n\n"
            "```md\n"
            "[不存在](missing.md)\n"
            "```\n"
            "行内 `[不存在二](missing.md)` 与 `https://example.com/x`。\n",
        )
        self.write("docs/a.md", "# Section\n\n## Section\n")
        self.write("docs/pic.png", "png\n")
        self.stage("README.md", "docs/a.md", "docs/pic.png")
        cp = self.gate()
        out = self.combined(cp)
        self.assertEqual(cp.returncode, 0, out)
        self.assertIn("Markdown 相对链接", out)

    def test_broken_link_is_blocked(self) -> None:
        self.write("README.md", "# Test\n\n[坏链接](missing.md)\n")
        self.stage("README.md")
        cp = self.gate()
        out = self.combined(cp)
        self.assertEqual(cp.returncode, 1, out)
        self.assertIn("Markdown 相对链接", out)
        self.assertIn("README.md", out)
        self.assertIn("missing.md", out)

    def test_gate_uses_staged_snapshot_not_working_tree(self) -> None:
        self.write("docs/a.md", "# A\n")
        self.write("README.md", "# Test\n\n[文档](docs/a.md)\n")
        self.stage("README.md", "docs/a.md")
        self.write("README.md", "# Test\n\n[坏](missing.md)\n")
        cp = self.gate()
        out = self.combined(cp)
        self.assertEqual(cp.returncode, 0, out)
        self.stage("README.md")
        cp = self.gate()
        out = self.combined(cp)
        self.assertEqual(cp.returncode, 1, out)
        self.assertIn("missing.md", out)

    def test_trailing_whitespace_is_blocked(self) -> None:
        self.write("README.md", "# Test\n\n末尾空格   \n")
        self.stage("README.md")
        cp = self.gate()
        out = self.combined(cp)
        self.assertEqual(cp.returncode, 1, out)
        self.assertIn("暂存差异空白检查", out)
        self.assertIn("末尾空格", out)

    def test_python_syntax_error_is_blocked(self) -> None:
        self.write("tools/bad.py", "def broken(:\n")
        self.stage("tools/bad.py")
        cp = self.gate()
        out = self.combined(cp)
        self.assertEqual(cp.returncode, 1, out)
        self.assertIn("全套模式", out)
        self.assertIn("Pylint", out)
        self.assertIn("syntax-error", out)
        self.assertIn("bad.py", out)

    def test_pylint_warning_is_blocked(self) -> None:
        self.write("tools/bad_import.py", "import os\n\nprint('ok')\n")
        self.stage("tools/bad_import.py")
        cp = self.gate()
        out = self.combined(cp)
        self.assertEqual(cp.returncode, 1, out)
        self.assertIn("Pylint", out)
        self.assertIn("W0611", out)
        self.assertIn("unused-import", out)
        self.assertIn("bad_import.py", out)

    def test_pylint_uses_staged_snapshot(self) -> None:
        self.write("tools/value.py", "print('ok')\n")
        self.stage("tools/value.py")
        self.write("tools/value.py", "import os\n\nprint('later')\n")
        cp = self.gate()
        out = self.combined(cp)
        self.assertEqual(cp.returncode, 0, out)
        self.assertIn("Pylint", out)

    def test_missing_pylint_config_is_blocked(self) -> None:
        self.git("rm", "-q", ".pylintrc")
        self.write("tools/value.py", "print('ok')\n")
        self.stage("tools/value.py")
        cp = self.gate()
        out = self.combined(cp)
        self.assertEqual(cp.returncode, 1, out)
        self.assertIn("Pylint", out)
        self.assertIn(".pylintrc", out)

    def test_project_pylint_config_enables_required_checks(self) -> None:
        config = (ROOT.parent / ".pylintrc").read_text(encoding="utf-8")
        self.assertIn("[MESSAGES CONTROL]", config)
        self.assertIn("disable = all", config)
        self.assertIn("enable = E,W,C0303,C0304", config)

    def test_pylint_dependency_is_pinned(self) -> None:
        requirements = (GATE_DIR / "requirements.txt").read_text(encoding="utf-8")
        self.assertIn("pylint==4.2.1", requirements)

    def test_json_syntax_error_is_blocked(self) -> None:
        self.write("config/bad.json", '{ "a": }\n')
        self.stage("config/bad.json")
        cp = self.gate()
        out = self.combined(cp)
        self.assertEqual(cp.returncode, 1, out)
        self.assertIn("JSON", out)
        self.assertIn("bad.json", out)

    @unittest.skipUnless(
        shutil.which("pwsh") or shutil.which("powershell"),
        "需要 PowerShell 解析器",
    )
    def test_powershell_syntax_error_is_blocked(self) -> None:
        self.write("tools/bad.ps1", "if ($true) {\n")
        self.stage("tools/bad.ps1")
        cp = self.gate()
        out = self.combined(cp)
        self.assertEqual(cp.returncode, 1, out)
        self.assertIn("PowerShell", out)
        self.assertIn("bad.ps1", out)

    def test_cli_smoke_failure_is_blocked(self) -> None:
        self.write(
            "ModAutoUpdate/9.SRC/mod-auto-update/scripts/autoupdate.py",
            "import sys\nprint('autoupdate test')\nsys.exit(3)\n",
        )
        self.stage("ModAutoUpdate/9.SRC/mod-auto-update/scripts/autoupdate.py")
        cp = self.gate()
        out = self.combined(cp)
        self.assertEqual(cp.returncode, 1, out)
        self.assertIn("命令行冒烟", out)
        self.assertIn("退出码 3", out)

    def test_pre_commit_hook_allows_valid_docs_commit(self) -> None:
        self.write("README.md", "# Test\n\n[说明](docs/a.md)\n")
        self.write("docs/a.md", "# A\n")
        self.stage("README.md", "docs/a.md")
        before = self.git("rev-parse", "HEAD").stdout.strip()
        cp = self.hook_commit("docs: gate hook smoke")
        out = self.combined(cp)
        self.assertEqual(cp.returncode, 0, out)
        self.assertIn("快速模式", out)
        after = self.git("rev-parse", "HEAD").stdout.strip()
        self.assertNotEqual(before, after)

    def test_pre_commit_hook_blocks_broken_docs_commit(self) -> None:
        before = self.git("rev-parse", "HEAD").stdout.strip()
        self.write("README.md", "# Test\n\n[坏](missing.md)\n")
        self.stage("README.md")
        cp = self.hook_commit("docs: should fail")
        out = self.combined(cp)
        self.assertNotEqual(cp.returncode, 0, out)
        self.assertIn("Markdown 相对链接", out)
        after = self.git("rev-parse", "HEAD").stdout.strip()
        self.assertEqual(before, after)


if __name__ == "__main__":
    unittest.main()
