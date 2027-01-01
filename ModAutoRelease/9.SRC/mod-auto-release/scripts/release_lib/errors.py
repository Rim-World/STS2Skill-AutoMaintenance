"""命令行错误的公共基类。"""

from __future__ import annotations


class ReleaseUsageError(Exception):
    """无法执行操作时抛出的错误，命令行退出码为 2。"""


class DescriptionUsageError(ReleaseUsageError):
    """description 快照或检查无法执行。"""


class ReadmeUsageError(ReleaseUsageError):
    """README 检查无法执行。"""


class PackageUsageError(ReleaseUsageError):
    """发布包核对或打包无法执行。"""


class GitHubError(ReleaseUsageError):
    """GitHub Release 查询或下载失败。"""


class ReleaseVerificationError(ReleaseUsageError):
    """Release 资产核对失败，命令行退出码为 1。"""
