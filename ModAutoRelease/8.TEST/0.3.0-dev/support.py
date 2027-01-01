"""ModAutoRelease 测试共用路径与命令行调用。"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

TEST_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = TEST_DIR.parents[1]
SKILL_SOURCE = PROJECT_ROOT / "9.SRC" / "mod-auto-release"
RELEASE_SCRIPT = SKILL_SOURCE / "scripts" / "release.py"


def run_cli(*args: str, temp_dir: Path | None = None, timeout: int = 90) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONUTF8"] = "1"
    if temp_dir is not None:
        for key in ("TEMP", "TMP", "TMPDIR"):
            env[key] = str(temp_dir)
    return subprocess.run(
        [sys.executable, "-B", str(RELEASE_SCRIPT), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
        timeout=timeout,
        check=False,
    )


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def combined_output(result: subprocess.CompletedProcess[str]) -> str:
    return (result.stdout or "") + (result.stderr or "")
