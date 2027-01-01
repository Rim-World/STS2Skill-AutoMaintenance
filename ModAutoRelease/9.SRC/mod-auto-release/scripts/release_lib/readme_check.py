"""README 结构与必要信息的检查。"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from .errors import ReadmeUsageError

MITNC_URL = "https://github.com/the-shop/mitnc"
MAX_SWITCH_LINE = 20
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)\n]+)\)")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
RISKY_HEADING_WORDS = (
    "更新日志",
    "版本历史",
    "版本信息",
    "变更记录",
    "测试声明",
    "测试结果",
    "免责声明",
    "已知限制",
    "限制说明",
    "changelog",
    "version history",
    "test statement",
    "test results",
    "disclaimer",
)

REQUIREMENTS = {
    "README.md": {
        "switch_target": "README.en.md",
        "sections": ("仓库结构", "构建与所需环境", "安装与使用", "许可证"),
        "license_heading": "许可证",
    },
    "README.en.md": {
        "switch_target": "README.md",
        "sections": ("Repository Structure", "Build and Requirements", "Installation and Usage", "License"),
        "license_heading": "License",
    },
}


@dataclass
class ReadmeCheckResult:
    passed: bool
    issues: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def _visible_lines(text: str) -> list[tuple[int, str, bool]]:
    """返回 (行号, 文本, 是否在围栏代码块内或围栏行)。"""
    result: list[tuple[int, str, bool]] = []
    fence_char: str | None = None
    fence_length = 0
    for number, line in enumerate(text.splitlines(), start=1):
        stripped = line.strip()
        match = re.match(r"^(`{3,}|~{3,})", stripped)
        if match:
            marker = match.group(1)
            if fence_char is None:
                fence_char = marker[0]
                fence_length = len(marker)
                result.append((number, line, True))
                continue
            if marker[0] == fence_char and len(marker) >= fence_length:
                fence_char = None
                fence_length = 0
                result.append((number, line, True))
                continue
        result.append((number, line, fence_char is not None))
    return result


def _headings(lines: list[tuple[int, str, bool]]) -> list[tuple[int, int, str]]:
    headings: list[tuple[int, int, str]] = []
    for number, line, in_code in lines:
        if in_code:
            continue
        match = HEADING_RE.match(line)
        if match:
            headings.append((number, len(match.group(1)), match.group(2).strip()))
    return headings


def _normalize_link_target(raw: str) -> str:
    target = raw.strip()
    if target.startswith("<") and target.endswith(">"):
        target = target[1:-1].strip()
    target = target.split()[0] if target.split() else target
    target = target.split("#", 1)[0]
    while target.startswith("./"):
        target = target[2:]
    return target


def _link_targets_in_line(line: str) -> list[str]:
    targets: list[str] = []
    for match in LINK_RE.finditer(line):
        targets.append(_normalize_link_target(match.group(1)))
    return targets


def _license_section(lines: list[tuple[int, str, bool]], heading_line: int) -> str:
    collected: list[str] = []
    started = False
    for number, line, in_code in lines:
        if number == heading_line:
            started = True
            continue
        if not started:
            continue
        if not in_code:
            match = HEADING_RE.match(line)
            if match and len(match.group(1)) <= 2:
                break
        collected.append(line)
    return "\n".join(collected)


def _check_one(mod_root: Path, filename: str) -> tuple[list[str], list[str]]:
    config = REQUIREMENTS[filename]
    path = mod_root / filename
    if not path.is_file():
        return [f"缺少文件：{filename}"], []
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return [f"无法以 UTF-8 读取 {filename}：{exc}"], []
    issues: list[str] = []
    warnings: list[str] = []
    lines = _visible_lines(text)
    headings = _headings(lines)
    h2_headings = [(number, title) for number, level, title in headings if level == 2]
    first_h2_line = h2_headings[0][0] if h2_headings else None

    limit_line = MAX_SWITCH_LINE if first_h2_line is None else min(MAX_SWITCH_LINE, first_h2_line - 1)
    found_switch = False
    for number, line, in_code in lines:
        if number > limit_line:
            break
        if in_code or (first_h2_line is not None and number >= first_h2_line):
            continue
        if config["switch_target"] in _link_targets_in_line(line):
            found_switch = True
            break
    if not found_switch:
        issues.append(
            f"{filename} 顶部（第一个二级标题之前、前 {MAX_SWITCH_LINE} 行内）缺少指向 {config['switch_target']} 的 Markdown 切换链接"
        )

    h2_titles = [title for _number, title in h2_headings]
    for required in config["sections"]:
        if required not in h2_titles:
            issues.append(f"{filename} 缺少二级标题：## {required}")

    required_set = set(config["sections"])
    for title in h2_titles:
        if title in required_set:
            continue
        lowered = title.lower()
        if any(word.lower() in lowered for word in RISKY_HEADING_WORDS):
            warnings.append(
                f"警告：{filename} 含固定四类章节之外的标题「{title}」，请确认内容来自 description，未擅自加入限制、测试声明、版本信息或更新日志"
            )

    license_heading = config["license_heading"]
    license_lines = [number for number, title in h2_headings if title == license_heading]
    if license_lines:
        section = _license_section(lines, license_lines[0])
        missing: list[str] = []
        if "MITNC" not in section:
            missing.append("MITNC")
        if "1.0" not in section:
            missing.append("1.0")
        if MITNC_URL not in section:
            missing.append(MITNC_URL)
        if missing:
            issues.append(
                f"{filename} 的「{license_heading}」章节缺少：" + "、".join(missing)
            )
    return issues, warnings


def check_readme(mod_root_value: str | Path) -> ReadmeCheckResult:
    mod_root = Path(mod_root_value)
    if not mod_root.exists():
        raise ReadmeUsageError(f"目标 mod 目录不存在：{mod_root}")
    if not mod_root.is_dir():
        raise ReadmeUsageError(f"目标 mod 路径不是目录：{mod_root}")
    mod_root = mod_root.resolve()
    issues: list[str] = []
    warnings: list[str] = []
    for filename in REQUIREMENTS:
        one_issues, one_warnings = _check_one(mod_root, filename)
        issues.extend(one_issues)
        warnings.extend(one_warnings)
    return ReadmeCheckResult(passed=not issues, issues=issues, warnings=warnings)
