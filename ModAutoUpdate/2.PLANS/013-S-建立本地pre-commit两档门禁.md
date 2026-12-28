# 建立本地 pre-commit 两档门禁计划

| 项目 | 内容 |
|---|---|
| 编号 | 013-S |
| 层级 | S（小计划） |
| 状态 | 进行中（2026-12-29 04:18） |
| 时间 | 2026-12-29 04:18 |
| 依据 | 用户更新两份 [AGENTS.md](../AGENTS.md)，要求推送，并按新要求选择合理的门禁流程 |

## 目标

按更新后的 `AGENTS.md` 建立完全在本机运行的 Git `pre-commit` 门禁，分开处理纯文档改动与代码改动，加入程序化隐私检查和默认本地 lint，并在推送前验证真实提交路径。

## 范围与步骤

1. 在 `8.TEST/0.4.0-dev/` 先行写明失败方式与验收基准 [TEST_CASES-04.md](../8.TEST/0.4.0-dev/TEST_CASES-04.md)，编写自动测试 `test_local_gate.py`，先取得红灯基线。
2. 在 `ModAutoUpdate/8.TEST/CI-CD/` 建立长期门禁文件：
   - `pre-commit`：Git 调用的入口，转交给 `gate.py`。
   - `gate.py`：读取暂存区快照，自动判定「纯文档快速门禁」或「代码全套门禁」，执行暂存差异空白、隐私、Markdown 相对链接、Python、JSON、PowerShell 与命令行冒烟检查。
   - `README.md`：登记启用方式、两档检查范围、限制与修复方法。
3. 在仓库本地设置 `core.hooksPath=ModAutoUpdate/8.TEST/CI-CD`，让已跟踪的 `pre-commit` 直接生效，不复制脚本到 `.git/hooks`。
4. 在根 `.gitignore` 补齐机密、密钥和工具工作痕迹的排除项；登记 [ADR-016](../4.ADR/016-门禁采用本地pre-commit与两档检查.md)、核验记录和索引。
5. 运行门禁自测、真实 `git commit` 的两档路径、现有 57 项回归测试和文档检查，保存完整日志；提交并推送。

## 不包含

- 不配置 GitHub Actions、Jenkins 等云端 CI，不联网执行外链检查。
- 不安装第三方 linter；本机未发现 Ruff、Flake8、Pylint，本轮用 Python 标准库与 PowerShell 解析器实现零依赖本地 lint。若以后要引入 Ruff，另行请求安装许可。
- 不在每次提交中重跑现有 57 项版本验收测试；这套测试仍用于版本改动后的完整回归。`pre-commit` 只保留提交前必需的基础检查与命令行冒烟。
- 不修改 `9.SRC/` 技能源码、版本号、r5 候选包和双目录已安装副本。
- 不清理历史文档中已提交的本机路径；隐私检查只约束本次新增或修改的行和新增路径。
