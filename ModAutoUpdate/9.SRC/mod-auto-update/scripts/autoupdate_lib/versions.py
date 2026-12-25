"""版本号规范化和 SemVer 优先级比较。"""

from __future__ import annotations

import re
from dataclasses import dataclass
from functools import total_ordering


GAME_VERSION_RE = re.compile(r"[0-9]+(?:\.[0-9]+){2,}(?:[-+][0-9A-Za-z.-]+)?")
SEMVER_RE = re.compile(
    r"(?P<major>[0-9]+)\.(?P<minor>[0-9]+)\.(?P<patch>[0-9]+)"
    r"(?:-(?P<prerelease>[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?"
    r"(?:\+(?P<build>[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?"
)


def normalize_version(raw: str) -> str:
    """规范化游戏版本号；保留测试和参考快照既有的格式规则。"""

    if not isinstance(raw, str):
        raise ValueError("版本号必须是字符串。")
    text = raw.strip()
    if text[:1] in ("v", "V"):
        text = text[1:]
    if not GAME_VERSION_RE.fullmatch(text):
        raise ValueError(
            f"版本号格式不合法：{raw!r}。应写成 0.115.0 或 v0.115.0。"
        )
    return text


def parse_version_core(raw: str) -> tuple[int, ...]:
    """提取合法游戏版本号的数字主段元组，供版本基线判断复用。"""

    normalized = normalize_version(raw)
    main = re.split(r"[-+]", normalized, maxsplit=1)[0]
    return tuple(int(part) for part in main.split("."))


def version_at_least(raw: str, minimum: tuple[int, ...]) -> bool:
    """判断版本号数字主段是否达到给定基线（含预发布同主版本）。"""

    return parse_version_core(raw) >= minimum


@total_ordering
@dataclass(frozen=True)
class SemVer:
    """可比较的 SemVer 值。构建元数据不参与比较，也不保存在对象中。"""

    major: int
    minor: int
    patch: int
    prerelease: tuple[str, ...] = ()

    def _compare(self, other: "SemVer") -> int:
        if not isinstance(other, SemVer):
            return NotImplemented
        core = (self.major, self.minor, self.patch)
        other_core = (other.major, other.minor, other.patch)
        if core != other_core:
            return -1 if core < other_core else 1
        if not self.prerelease and not other.prerelease:
            return 0
        if not self.prerelease:
            return 1
        if not other.prerelease:
            return -1
        for left, right in zip(self.prerelease, other.prerelease):
            if left == right:
                continue
            left_numeric = left.isdigit()
            right_numeric = right.isdigit()
            if left_numeric and right_numeric:
                return -1 if int(left) < int(right) else 1
            if left_numeric != right_numeric:
                return -1 if left_numeric else 1
            return -1 if left < right else 1
        if len(self.prerelease) == len(other.prerelease):
            return 0
        return -1 if len(self.prerelease) < len(other.prerelease) else 1

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, SemVer):
            return NotImplemented
        return self._compare(other) == 0

    def __lt__(self, other: "SemVer") -> bool:
        result = self._compare(other)
        if result is NotImplemented:
            return NotImplemented
        return result < 0

    def __str__(self) -> str:
        text = f"{self.major}.{self.minor}.{self.patch}"
        if self.prerelease:
            text += "-" + ".".join(self.prerelease)
        return text


def parse_semver(raw: str) -> SemVer | None:
    """把版本或标签解析为 SemVer；不合法时返回 None，不按字符串猜大小。"""

    if not isinstance(raw, str):
        return None
    text = raw.strip()
    if text[:1] in ("v", "V"):
        text = text[1:]
    match = SEMVER_RE.fullmatch(text)
    if match is None:
        return None
    prerelease = (
        tuple(match.group("prerelease").split("."))
        if match.group("prerelease")
        else ()
    )
    return SemVer(
        major=int(match.group("major")),
        minor=int(match.group("minor")),
        patch=int(match.group("patch")),
        prerelease=prerelease,
    )
