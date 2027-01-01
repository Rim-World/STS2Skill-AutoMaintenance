# 工具与自写脚本索引

本文件登记开发 AutoUpdate 使用的外部工具与自写脚本。

> 最后更新：2027-01-01 22:40

2026-12-24：第一版 `autoupdate.py` 只使用下表中的本机 Python 3.14.7、ilspycmd 9.1.0.7988、git 和 `gh 2.97.0`，没有新增或下载外部工具。`deps check` 通过本机已登录的 `gh api` 或匿名 HTTPS 只读查询 GitHub 官方接口，不保存 token。

## 外部工具依赖

| 时间 | 工具 | 版本 | 用途 | 来源 | 安装方式 |
|---|---|---|---|---|---|
| 2026-12-22 | Python | 3.14.7 | 规划运行 `sts2mod` 命令行 | 本机已有 | 全局安装 |
| 2026-12-22 | .NET SDK | 9.0.321 | 编译 C# mod、运行 MSBuild | 本机已有 | 全局安装 |
| 2026-12-22 | ilspycmd | 9.1.0.7988 | 反编译 `sts2.dll` | 本机已有 | `dotnet tool` |
| 2026-12-22 | Godot | 4.5.1.stable.mono | 资源导入与 PCK 导出 | 本机已有 | 免安装 |
| 2026-12-22 | git | 本机已安装 | 仓库状态、提交与差异 | 本机已有 | 全局安装 |
| 2026-12-22 | gh | 2.97.0 | 依赖检查的 GitHub 官方接口只读查询 | 本机已有，已登录 | 全局安装 |
| 2027-01-01 | Pylint | 4.2.1 | 本地全套门禁的 Python 静态检查 | PyPI 官方源 | 当前 Python 虚拟环境执行 `python -m pip install pylint==4.2.1`；依赖清单见 `8.TEST/CI-CD/requirements.txt` |

Pylint 安装到现有 Python 3.14.7 虚拟环境，未写入新的系统环境变量；同批安装的依赖还有 astroid 4.4.2、dill 0.4.1、isort 9.0.2、mccabe 0.7.0、mypy-extensions 1.2.0、platformdirs 4.16.0 与 tomlkit 0.15.3。安装日志在 `TMP/0.4.0-dev/pylint-install.log`，未安装到项目 `TOOLS/`，因为门禁在 Python 子进程中直接调用当前环境的 Pylint。

## 自写脚本

技能交付物的工具源码放在 `9.SRC/mod-auto-update/`，不放入本目录；开发维护辅助脚本统一收纳在 [scripts/](scripts/scripts.md)：

- [sync-skill.ps1](scripts/sync-skill.ps1)：同步安装技能到 `%USERPROFILE%\.dsh\skills\mod-auto-update` 与 `%USERPROFILE%\.agents\skills\mod-auto-update`，可选打包候选 ZIP 并逐文件校验 SHA-256。
