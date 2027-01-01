"""把技能源码加入导入路径，测试内部的资产选择函数。"""

from __future__ import annotations

import sys

from support import SKILL_SOURCE

SCRIPTS = SKILL_SOURCE / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from release_lib.github_release import select_runtime_asset  # noqa: E402

__all__ = ["select_runtime_asset"]
