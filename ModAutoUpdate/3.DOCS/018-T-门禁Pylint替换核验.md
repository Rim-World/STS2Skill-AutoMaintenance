# 门禁 Pylint 替换核验

> 2027-01-02 更正：本文记录 2027-01-01 的 Pylint 替换结果。当时为发布技能测试重装了 r2；后续 ModAutoRelease 已生成 r3，测试增至 66 项。目标仓库当时且现在都已有本地仓库，后续已快进并在 SourceTree 核对，详见 [004-T](../../ModAutoRelease/3.DOCS/004-T-本地仓库同步与技能背景修订核验.md)。本文的 r2 与 65 项是当时状态。

| 项目 | 内容 |
|---|---|
| 类型 | T，任务核验与经验 |
| 验证时间 | 2027-01-01 22:08 至 22:40（北京时间） |
| 验证版本 | `0.4.0-dev`（本地门禁、文档与 r11 源码）；ModAutoRelease `0.2.0-dev` r2 |
| 依据 | 用户要求为本机安装并配置 Pylint，再为本项目配置并替换原有 lint；[计划 019-S](../2.PLANS/019-S-用pylint替换门禁lint.md)、[ADR-017](../4.ADR/017-门禁Python静态检查采用pylint.md) |

## 1. 安装与配置

- 在门禁使用的现有 Python 3.14.7 虚拟环境执行 `python -m pip install pylint==4.2.1`，来源为 PyPI。安装版本为 Pylint 4.2.1，同时安装 astroid 4.4.2、dill 0.4.1、isort 9.0.2、mccabe 0.7.0、mypy-extensions 1.2.0、platformdirs 4.16.0 与 tomlkit 0.15.3，共 8 个发行包；新增 site-packages 文件约 12.7 MB。没有写入新的系统环境变量，也没有把 Pylint 放入技能运行包。
- 根目录新增 `.pylintrc`，显式启用错误（E）、警告（W）、行尾空白（C0303）和末尾换行（C0304），关闭纯风格与结构重构规则。门禁依赖固定为 `ModAutoUpdate/8.TEST/CI-CD/requirements.txt` 中的 `pylint==4.2.1`。
- 全套门禁导出暂存快照后，以快照内 `.pylintrc` 运行 `python -B -m pylint --output-format=json2`；诊断转换为含相对路径、行号、消息编号和规则名的失败项。缺配置、未安装、超时或异常输出均阻断提交，不再调用旧的 `compile`/手写 Python 格式检查。
- JSON、PowerShell 语法、隐私、链接、暂存空白和 AutoUpdate 命令行冒烟检查保留；纯文档仍只走快速模式，不触发 Pylint。

## 2. 基线与修复

- 默认 Pylint 规则在 38 个已跟踪 Python 文件上报告 580 条：约定类 464、警告 29、重构类 87。29 条警告包括 16 条 `subprocess-run-check`、10 条 `unused-import`、2 条 `broad-exception-caught` 与 1 条 `arguments-differ`。
- 全部警告通过代码修复：为 `subprocess.run` 显式补 `check=False`；删除未使用导入；将顶层与单个上游查询的异常捕获收窄为已知运行异常；让 GitHub 查询覆盖方法与基类签名一致。没有加入局部 `disable`、`noqa` 或配置屏蔽来掩盖警告。
- 修复涉及 AutoUpdate 的 `cli.py`、`dependencies.py`、`github.py`、`snapshots.py` 与 AutoRelease 的 `github_release.py`，成功路径行为不变；对应技能重新安装并生成 AutoUpdate `r11`（53,166 字节，SHA-256 `F1A2A9294FB18DCBB4C1FBBD4BA5378E13143E84B69DF09264C5A0AE056EDA7B`）与 AutoRelease `r2`（24,435 字节，SHA-256 `FA26A96851DC9503B779282CEA2FD7FBC79487EABA00C948AA8F1E1AFC19F28F`）。
- 运行 `python -m pylint --rcfile .pylintrc --score=n --reports=n --persistent=n <38 个已跟踪 Python 文件>`，退出码 0、无诊断，日志 `136-pylint-clean.log`。

## 3. 测试与教训

- 先写第十组失败方式并扩展门禁测试至 22 项。替换前首轮 5 项失败、2 项缺失文件报错（日志 `134`），覆盖 Pylint 未调用、缺配置未阻断和依赖清单/配置不存在。
- 首轮接入后 20 项通过、2 项失败，原因是失败摘要仍只写「代码静态检查」，没有出现工具名；修正公共失败标题为「Pylint、JSON、PowerShell」后，22 项全部通过（日志 `137`）。Pylint 正确识别了未使用导入、语法错误、缺配置与暂存快照隔离。
- 规则测试分别在安装打包前失败、完成后通过：AutoUpdate 18 项基线 5 项失败（日志 `138`），完成 r11 文档与包后全部通过（日志 `140`）；ModAutoRelease 10 项基线 5 项失败（日志 `013`），完成 r2 后全部通过（日志 `015`）。
- 其他相关测试最终结果见下节回填；开发过程中没有执行游戏实机测试或独立子代理审阅。

## 4. 实际验证汇总

- `python -m pylint --version`：输出 `pylint 4.2.1`。
- 项目配置的 Pylint：38 个 Python 文件通过。
- 本地门禁自测：22 项通过。
- 技能安装与候选包：AutoUpdate 15 个文件、ModAutoRelease 12 个文件，均与双安装目录和当前候选包逐字节一致。
- 统一提交通过本地全套门禁（2027-01-01 22:50，耗时 16.19 秒）：暂存空白、隐私、160 个 Markdown、577 条相对链接、Pylint 38 个 Python 文件、JSON 2 个、PowerShell 2 个和命令行冒烟全部通过，日志 `146`；门禁本身不替代完整测试、真实维护或游戏实机验收。
- 最终自动回归：AutoUpdate 97 项通过（`test_autoupdate` 17、`test_diff_and_dependencies` 28、`test_audit_fixes` 12、`test_local_gate` 22、`test_skill_revision_rules` 18；日志 `141` 至 `145`，各脚本退出码 0）；ModAutoRelease 65 项通过（16+16+23+10；日志 `016` 至 `019`，各脚本退出码 0）。
