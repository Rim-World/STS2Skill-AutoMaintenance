# 临时文件登记

本文件登记项目内的临时文件、中间文件与过程文件。0.4.0-dev 留下一个空的误建目录，以及一次语法检查误生成的 Python 字节码缓存。

> 最后更新：2026-12-24 22:49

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

## 0.1.0

| 文件名 | 创建时间 | 是否清理 | 文件大小（KB） | 用途 | 引用和复用 |
|---|---|---|---:|---|---|

后续如有临时文件，按版本放入 `TMP/<版本>/` 并在此登记。项目外临时文件登记在 [out-of-project.md](out-of-project.md)。
