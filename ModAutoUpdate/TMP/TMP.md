# 临时文件登记

本文件登记项目内的临时文件、中间文件与过程文件。0.4.0-dev 保留早期的空日志目录与字节码缓存、2027-01-01 的 Pylint 安装与目标仓库只读核对资料，以及 2027-01-02 的历史清洗过程记录。

> 最后更新：2027-01-02 04:19

## 0.4.0-dev

| 文件名 | 创建时间 | 是否清理 | 文件大小（KB） | 用途 | 引用和复用 |
|---|---|---|---:|---|---|
| `misplaced-empty-log-dirs/` | 2026-12-24 22:04 | 否 | 0.0 | 误建的空日志目录（无文件，仅保留未删除） | 否 |
| `pycompile-cache-20261224-224246/scripts/__pycache__/autoupdate.cpython-314.pyc` | 2026-12-24 22:42 | 否 | 0.5 | 语法检查误生成的入口字节码，已从源码目录移出 | 否 |
| `pycompile-cache-20261224-224246/scripts/autoupdate_lib/__pycache__/cli.cpython-314.pyc` | 2026-12-24 22:42 | 否 | 11.3 | 语法检查误生成的字节码，已从源码目录移出 | 否 |
| `pycompile-cache-20261224-224246/scripts/autoupdate_lib/__pycache__/config.cpython-314.pyc` | 2026-12-24 22:42 | 否 | 7.6 | 语法检查误生成的字节码，已从源码目录移出 | 否 |
| `pycompile-cache-20261224-224246/scripts/autoupdate_lib/__pycache__/dependencies.cpython-314.pyc` | 2026-12-24 22:42 | 否 | 51.9 | 语法检查误生成的字节码，已从源码目录移出 | 否 |
| `pycompile-cache-20261224-224246/scripts/autoupdate_lib/__pycache__/diffing.cpython-314.pyc` | 2026-12-24 22:42 | 否 | 30.8 | 语法检查误生成的字节码，已从源码目录移出 | 否 |
| `pycompile-cache-20261224-224246/scripts/autoupdate_lib/__pycache__/github.cpython-314.pyc` | 2026-12-24 22:42 | 否 | 12.7 | 语法检查误生成的字节码，已从源码目录移出 | 否 |
| `pycompile-cache-20261224-224246/scripts/autoupdate_lib/__pycache__/snapshots.cpython-314.pyc` | 2026-12-24 22:42 | 否 | 43.7 | 语法检查误生成的字节码，已从源码目录移出 | 否 |
| `pycompile-cache-20261224-224246/scripts/autoupdate_lib/__pycache__/versions.cpython-314.pyc` | 2026-12-24 22:42 | 否 | 6.4 | 语法检查误生成的字节码，已从源码目录移出 | 否 |
| `0.4.0-dev/pylint-install.log` | 2027-01-01 22:14 | 否 | 2.0 | `python -m pip install pylint==4.2.1` 的完整安装日志 | 是 |
| `0.4.0-dev/pylint-baseline.json` | 2027-01-01 22:15 | 否 | 455.3 | 替换前默认 Pylint 规则在 38 个文件上的结构化基线 | 是 |
| `0.4.0-dev/pylint-baseline.log` | 2027-01-01 22:15 | 否 | 0.0 | 基线运行退出码记录 | 是 |
| `0.4.0-dev/CharacterModIsolation-main.zip` | 2027-01-01 22:26 | 是 | 744.0 | 目标仓库归档下载超时留下的不完整文件；2027-01-02 经用户许可移入回收站 | 否 |
| `0.4.0-dev/incomplete-clone-CharacterModIsolation/` | 2027-01-01 22:09 | 是 | 16,082.8 | 中断克隆的 `.git` 中间目录（22 个文件）；2027-01-02 经用户许可移入回收站 | 否 |
| `0.4.0-dev/target-api/tree.tsv` | 2027-01-01 22:29 | 否 | 26.4 | 目标仓库 `main` 的递归文件清单 | 是 |
| `0.4.0-dev/target-api/AGENTS.md` | 2027-01-01 22:29 | 否 | 54.2 | 目标仓库规则副本 | 是 |
| `0.4.0-dev/target-api/README.md` | 2027-01-01 22:29 | 否 | 32.8 | 目标仓库旧 README 副本 | 是 |
| `0.4.0-dev/target-api/LICENSE` | 2027-01-01 22:29 | 否 | 5.0 | 目标仓库许可证副本 | 是 |
| `0.4.0-dev/target-api/9.SRC_mod_manifest.json` | 2027-01-01 22:29 | 否 | 0.5 | 目标模组清单副本 | 是 |
| `0.4.0-dev/target-api/9.SRC_README.md` | 2027-01-01 22:29 | 否 | 35.6 | 目标仓库源码说明副本 | 是 |
| `0.4.0-dev/target-api/description_角色模组隔离_中文.md` | 2027-01-01 22:29 | 否 | 6.0 | 目标仓库中文描述副本 | 是 |
| `0.4.0-dev/target-api/description_角色模组隔离_英文.md` | 2027-01-01 22:29 | 否 | 7.0 | 目标仓库英文描述副本 | 是 |
| `0.4.0-dev/target-api/file_.gitignore` | 2027-01-01 22:30 | 否 | 1.0 | 目标仓库忽略规则副本 | 是 |
| `0.4.0-dev/target-api/file_9.SRC_CHANGELOG.md` | 2027-01-01 22:30 | 否 | 33.9 | 目标仓库源码更新日志副本 | 是 |
| `0.4.0-dev/target-api/file_9.SRC_CharacterModIsolation.csproj` | 2027-01-01 22:30 | 否 | 6.7 | 目标工程文件副本，用于核对构建与部署事实 | 是 |
| `0.4.0-dev/target-api/file_9.SRC_tools_check-built-version.ps1` | 2027-01-01 22:30 | 否 | 0.9 | 目标构建版本检查脚本副本 | 是 |
| `0.4.0-dev/target-api/file_9.SRC_tools_check-ritsu-version.ps1` | 2027-01-01 22:30 | 否 | 1.9 | 目标 RitsuLib 版本检查脚本副本 | 是 |
| `0.4.0-dev/target-api/remote-README.md` | 2027-01-01 22:36 | 否 | 8.3 | 提交后远端中文 README 的只读回读副本 | 是 |
| `0.4.0-dev/target-api/remote-README.en.md` | 2027-01-01 22:36 | 否 | 9.5 | 提交后远端英文 README 的只读回读副本 | 是 |
| `0.4.0-dev/target-work/README.md` | 2027-01-01 22:32 | 否 | 8.3 | 准备提交的新中文 README | 是 |
| `0.4.0-dev/target-work/README.en.md` | 2027-01-01 22:32 | 否 | 9.5 | 准备提交的新英文 README | 是 |
| `0.4.0-dev/target-work/LICENSE` | 2027-01-01 22:30 | 否 | 5.0 | README 检查用许可证副本 | 是 |
| `0.4.0-dev/target-work/description/角色模组隔离_中文.md` | 2027-01-01 22:30 | 否 | 6.0 | description 无改动检查用中文副本 | 是 |
| `0.4.0-dev/target-work/description/角色模组隔离_英文.md` | 2027-01-01 22:30 | 否 | 7.0 | description 无改动检查用英文副本 | 是 |
| `0.4.0-dev/history-sanitize.py` | 2027-01-02 04:09 | 是 | 4.2 | Git 历史清洗脚本，含路径匹配字面量；用毕移入回收站 | 否 |
| `0.4.0-dev/history-rewrite-filter-branch.log` | 2027-01-02 04:11 | 是 | 5.6 | `filter-branch` 完整输出；用毕移入回收站 | 否 |

## 0.1.0

| 文件名 | 创建时间 | 是否清理 | 文件大小（KB） | 用途 | 引用和复用 |
|---|---|---|---:|---|---|

后续如有临时文件，按版本放入 `TMP/<版本>/` 并在此登记。项目外临时文件登记在 [out-of-project.md](out-of-project.md)。
