#!/usr/bin/env python3
"""AutoUpdate 命令行入口。"""

from __future__ import annotations

import sys

sys.dont_write_bytecode = True

from autoupdate_lib.cli import main


if __name__ == "__main__":
    sys.exit(main())
