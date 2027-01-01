# 测试文件登记

本目录登记 ModAutoRelease 开发过程中的测试用例、测试脚本与日志。测试日志与临时工作目录含本机路径，已被 `.gitignore` 排除，只保留在本机。0.3.0-dev 起新增发布包排除 `.pdb`、新版本草稿发布与公开资产清理核验。

> 最后更新：2027-01-02 05:12

## 0.1.0-dev

| 文件名 | 创建时间 | 是否清理 | 文件大小（KB） | 用途 | 引用和复用 |
|---|---|---|---:|---|---|
| `TEST_CASES-01.md` | 2027-01-01 21:07 | 否 | 1.9 | 第一版失败方式与验收基准 | 是 |
| `support.py` | 2027-01-01 21:07 | 否 | 1.2 | 测试共用路径与命令行调用 | 是 |
| `release_assets_helper.py` | 2027-01-01 21:07 | 否 | 0.4 | 导入并测试 Release 资产选择函数 | 是 |
| `test_description_guard.py` | 2027-01-01 21:07 | 否 | 7.5 | description 快照、数字改动计数、10 字节上限、非数字与非 `.md` 拒绝（16 项） | 是 |
| `test_readme_check.py` | 2027-01-01 21:07 | 否 | 7.2 | README 文件、顶部互链、必需标题、许可证与可疑标题警告（16 项） | 是 |
| `test_release_package.py` | 2027-01-01 21:07 | 否 | 11.8 | 发布包布局、文件集合、逐字节比较、危险条目、打包与资产选择（23 项） | 是 |
| `test_skill_rules.py` | 2027-01-01 21:07 | 否 | 6.2 | 手动调用头部、规则文本、安装副本与 r2 包一致性（10 项） | 是 |
| `logs/001-baseline-test_description_guard.log` | 2027-01-01 21:07 | 否 | 17.2 | 实现前失败基线：description 护栏 | 是 |
| `logs/001-baseline-test_readme_check.log` | 2027-01-01 21:07 | 否 | 15.1 | 实现前失败基线：README 检查 | 是 |
| `logs/001-baseline-test_release_package.log` | 2027-01-01 21:07 | 否 | 21.0 | 实现前失败基线：发布包与资产选择 | 是 |
| `logs/001-baseline-test_skill_rules.log` | 2027-01-01 21:07 | 否 | 15.5 | 实现前失败基线：技能规则与打包 | 是 |
| `logs/002-impl-first-test_description_guard.log` | 2027-01-01 21:10 | 否 | 1.9 | 首版实现后 description 测试通过 | 是 |
| `logs/002-impl-first-test_readme_check.log` | 2027-01-01 21:11 | 否 | 1.9 | 首版实现后 README 测试通过 | 是 |
| `logs/002-impl-first-test_release_package.log` | 2027-01-01 21:11 | 否 | 4.7 | 首版实现后发布包测试：两项构造失败（反斜杠、加密标志） | 是 |
| `logs/003-impl-fix-two-tests.log` | 2027-01-01 21:12 | 否 | 3.6 | 修正加密测试后仍剩反斜杠测试失败 | 是 |
| `logs/004-impl-package-tests-pass.log` | 2027-01-01 21:13 | 否 | 2.6 | 发布包与资产选择 23 项测试全部通过 | 是 |
| `logs/005-install-package-r1.log` | 2027-01-01 21:13 | 否 | 0.7 | r1 中间候选包与双目录同步 12 个文件一致 | 是 |
| `logs/006-skill-rules-after-install.log` | 2027-01-01 21:14 | 否 | 1.2 | 首次安装后技能规则测试通过 | 是 |
| `logs/007-real-release-phantom-killer.log` | 2027-01-01 21:14 | 否 | 0.8 | 真实 Release 只读核对：布局正确但与已安装副本 3 个文件内容不一致 | 是 |
| `logs/007-real-release-prismatic-gem.log` | 2027-01-01 21:14 | 否 | 1.0 | 真实 Release 只读核对：散文件顶层布局失败 | 是 |
| `logs/008-real-release-osty.log` | 2027-01-01 21:14 | 否 | 1.2 | 真实 Release 只读核对：反斜杠条目失败 | 是 |
| `logs/008-real-release-revert-synchronize.log` | 2027-01-01 21:14 | 否 | 0.8 | 真实 Release 只读核对：通过 | 是 |
| `logs/009-readme-boundary-tests.log` | 2027-01-01 21:18 | 否 | 2.0 | README 顶部第 20 行边界测试通过（16 项） | 是 |
| `logs/010-install-package-r2.log` | 2027-01-01 21:19 | 否 | 0.7 | r2 候选包与双目录同步 12 个文件一致 | 是 |
| `logs/011-skill-rules-r2.log` | 2027-01-01 21:19 | 否 | 1.2 | r2 安装后技能规则测试通过 | 是 |
| `logs/012-all-tests-r2.log` | 2027-01-01 21:20 | 否 | 7.7 | 最终 65 项回归全部通过，四个脚本退出码为 0 | 是 |
| `logs/013-real-release-revert-synchronize-modroot.log` | 2027-01-01 21:24 | 否 | 0.8 | 用 `--mod-root` 自动推断仓库再次只读核对 RevertSynchronize：通过；目标仓库干净 | 是 |

## 0.2.0-dev

| 文件名 | 创建时间 | 是否清理 | 文件大小（KB） | 用途 | 引用和复用 |
|---|---|---|---:|---|---|
| `TEST_CASES-01.md` | 2027-01-01 21:44 | 否 | 2.2 | 20 字节、README 不备份、显式调用授权替换的失败方式与验收基准 | 是 |
| `TEST_CASES-02.md` | 2027-01-01 22:44 | 否 | 1.7 | DSH 手动调用、r2 包与真实发布包修复的失败方式与验收基准 | 是 |
| `support.py` | 2027-01-01 21:44 | 否 | 1.2 | 测试共用路径与命令行调用 | 是 |
| `release_assets_helper.py` | 2027-01-01 21:44 | 否 | 0.4 | 导入并测试 Release 资产选择函数 | 是 |
| `test_description_guard.py` | 2027-01-01 21:44 | 否 | 7.6 | description 20 字节边界、非数字与非 `.md` 拒绝（16 项） | 是 |
| `test_readme_check.py` | 2027-01-01 21:44 | 否 | 7.2 | README 结构检查回归（16 项） | 是 |
| `test_release_package.py` | 2027-01-01 21:44 | 否 | 11.8 | 发布包布局、内容、安全与打包回归（23 项） | 是 |
| `TEST_CASES-03.md` | 2027-01-02 00:18 | 否 | 1.5 | 已有本地仓库背景、快进同步、保留本地改动、正常提交推送与清理要求 | 是 |
| `test_skill_rules.py` | 2027-01-01 21:44 | 否 | 7.6 | 手动调用头部、DSH 入口说明、已有本地仓库规则、安装副本与 0.2.0-dev r3 包一致性（11 项） | 是 |
| `logs/001-baseline-test_description_guard.log` | 2027-01-01 21:45 | 否 | 3.9 | 实现前失败基线：20 字节边界 2 项失败 | 是 |
| `logs/001-baseline-test_readme_check.log` | 2027-01-01 21:45 | 否 | 2.1 | 实现前回归：README 检查 16 项通过 | 是 |
| `logs/001-baseline-test_release_package.log` | 2027-01-01 21:45 | 否 | 2.7 | 实现前回归：发布包 23 项通过 | 是 |
| `logs/001-baseline-test_skill_rules.log` | 2027-01-01 21:45 | 否 | 40.6 | 实现前失败基线：技能规则 10 项失败 | 是 |
| `logs/002-core-test_description_guard.log` | 2027-01-01 21:47 | 否 | 1.9 | 修改护栏后 description 16 项通过 | 是 |
| `logs/002-core-test_readme_check.log` | 2027-01-01 21:47 | 否 | 2.0 | 修改后 README 检查 16 项通过 | 是 |
| `logs/002-core-test_release_package.log` | 2027-01-01 21:47 | 否 | 2.6 | 修改后发布包测试 23 项通过 | 是 |
| `logs/003-install-package-0.2.0-dev-r1.log` | 2027-01-01 21:47 | 否 | 0.7 | 双目录安装与 0.2.0-dev r1 打包一致 | 是 |
| `logs/004-skill-rules.log` | 2027-01-01 21:47 | 否 | 1.2 | 安装打包后技能规则 10 项通过 | 是 |
| `logs/005-all-tests.log` | 2027-01-01 21:48 | 否 | 7.7 | 全量 65 项回归全部通过，四个退出码为 0 | 是 |
| `logs/006-real-release-revert-synchronize.log` | 2027-01-01 21:48 | 否 | 1.1 | 新版本在线只读核对：下载返回 HTTP 502，退出码 2 | 是 |
| `logs/007-real-release-revert-synchronize-retry.log` | 2027-01-01 21:49 | 否 | 1.1 | 再次在线只读核对：仍为 HTTP 502，退出码 2 | 是 |
| `logs/008-target-release-check-online.log` | 2027-01-01 22:31 | 否 | 1.1 | 目标仓库 v0.5.8 在线核对：下载成功，因散文件布局失败 | 是 |
| `logs/009-target-readme-check.log` | 2027-01-01 22:32 | 否 | 0.5 | 目标仓库 description 未改动、双语 README 结构检查通过 | 是 |
| `logs/010-target-release-repair.log` | 2027-01-01 22:34 | 否 | 1.3 | 目标仓库同名修复包生成、离线核对与 gh --clobber 上传成功 | 是 |
| `logs/011-target-release-recheck.log` | 2027-01-01 22:34 | 否 | 1.3 | 远端资产元数据确认更新，在线复核 4 个文件逐字节一致 | 是 |
| `logs/012-target-readme-publish.log` | 2027-01-01 22:36 | 否 | 0.7 | 目标 README 通过 Git Data API 提交，远端提交 c5fd346 | 是 |
| `logs/013-skill-rules-r2-first-fail.log` | 2027-01-01 22:38 | 否 | 11.5 | r2 规则测试基线：10 项中 5 项失败 | 是 |
| `logs/014-install-package-0.2.0-dev-r2.log` | 2027-01-01 22:39 | 否 | 0.7 | 双目录安装与 0.2.0-dev r2 包 12 个文件逐字节一致 | 是 |
| `logs/015-skill-rules-r2-pass.log` | 2027-01-01 22:39 | 否 | 1.2 | 完成 r2 安装和 DSH 声明后技能规则 10 项通过 | 是 |
| `logs/016-description-guard-r2-final.log` | 2027-01-01 22:46 | 否 | 1.9 | 最终 description 护栏回归 16 项通过 | 是 |
| `logs/017-readme-check-r2-final.log` | 2027-01-01 22:46 | 否 | 2.1 | 最终 README 结构检查回归 16 项通过 | 是 |
| `logs/018-release-package-r2-final.log` | 2027-01-01 22:46 | 否 | 2.7 | 最终发布包与资产选择回归 23 项通过 | 是 |
| `logs/019-skill-rules-r2-final.log` | 2027-01-01 22:46 | 否 | 1.3 | 最终技能规则与 r2 安装包一致性测试 10 项通过 | 是 |
| `logs/020-skill-rules-r2-after-backfill.log` | 2027-01-01 22:52 | 否 | 1.2 | 回填提交编号与验证记录后 10 项规则测试通过 | 是 |
| `logs/021-skill-local-repo-r3-first-fail.log` | 2027-01-02 00:15 | 否 | 109.4 | r3 规则测试失败基线：本地仓库背景断言与 r3 包检查未通过 | 是 |
| `logs/022-install-package-0.2.0-dev-r3.log` | 2027-01-02 00:16 | 否 | 0.7 | 双目录安装与 0.2.0-dev r3 包 12 个文件逐字节一致 | 是 |
| `logs/023-skill-rules-r3-pass.log` | 2027-01-02 00:17 | 否 | 10.7 | 首次复跑：仅中文措辞断言失败，记录后修正测试 | 是 |
| `logs/024-skill-rules-r3-pass.log` | 2027-01-02 00:17 | 否 | 1.4 | 改为检查 `git commit` 与 `git push` 后 11 项通过 | 是 |
| `logs/025-description-guard-r3-final.log` | 2027-01-02 00:18 | 否 | 1.9 | 最终 description 护栏回归 16 项通过 | 是 |
| `logs/026-readme-check-r3-final.log` | 2027-01-02 00:18 | 否 | 2.1 | 最终 README 结构检查回归 16 项通过 | 是 |
| `logs/027-release-package-r3-final.log` | 2027-01-02 00:18 | 否 | 2.7 | 最终发布包与资产选择回归 23 项通过 | 是 |
| `logs/028-skill-rules-r3-final.log` | 2027-01-02 00:18 | 否 | 1.4 | 最终本地仓库规则、技能规则与 r3 安装包一致性 11 项通过 | 是 |
| `logs/029-target-local-repo-readme-check.log` | 2027-01-02 00:18 | 否 | 0.4 | 真实本地仓库状态、提交值与 README 检查通过 | 是 |
| `logs/030-install-package-0.2.0-dev-r3-clean.log` | 2027-01-02 00:25 | 否 | 0.7 | 改用 `%USERPROFILE%` 后重装并生成最终 r3 包，12 个文件逐字节一致 | 是 |
| `logs/031-description-guard-r3-final2.log` | 2027-01-02 00:26 | 否 | 1.9 | 最终 r3 的 description 护栏回归 16 项通过 | 是 |
| `logs/032-readme-check-r3-final2.log` | 2027-01-02 00:26 | 否 | 2.1 | 最终 r3 的 README 结构检查回归 16 项通过 | 是 |
| `logs/033-release-package-r3-final2.log` | 2027-01-02 00:26 | 否 | 2.7 | 最终 r3 的发布包与资产选择回归 23 项通过 | 是 |
| `logs/034-skill-rules-r3-final2.log` | 2027-01-02 00:26 | 否 | 1.4 | 最终 r3 的本地仓库规则、技能规则与安装包一致性 11 项通过 | 是 |
| `logs/035-skill-rules-r3-after-backfill.log` | 2027-01-02 00:29 | 否 | 1.4 | 回填提交编号与完成状态后 11 项技能规则测试通过 | 是 |

## 0.3.0-dev

| 文件名 | 创建时间 | 是否清理 | 文件大小（KB） | 用途 | 引用和复用 |
|---|---|---|---:|---|---|
| `TEST_CASES-04.md` | 2027-01-02 04:58 | 否 | 2.4 | 排除 PDB 与新版本发布、公开资产重建的失败方式和验收基准 | 是 |
| `support.py` | 2027-01-02 04:46 | 否 | 1.2 | 测试共用路径与命令行调用 | 是 |
| `release_assets_helper.py` | 2027-01-02 04:46 | 否 | 0.4 | 导入并测试 Release 资产选择函数 | 是 |
| `test_description_guard.py` | 2027-01-02 04:46 | 否 | 7.6 | description 20 字节边界、非数字与非 `.md` 拒绝（16 项） | 是 |
| `test_readme_check.py` | 2027-01-02 04:46 | 否 | 7.2 | README 文件、互链、标题、许可证与警告（16 项） | 是 |
| `test_release_package.py` | 2027-01-02 04:46 | 否 | 13.0 | 发布包布局、内容、`.pdb` 排除与含 `.pdb` 拒绝、安全与打包（25 项） | 是 |
| `test_release_publish.py` | 2027-01-02 04:47 | 否 | 9.3 | 新版本标签、草稿、上传、在线核对、发布、发布前后失败与回滚（7 项） | 是 |
| `test_skill_rules.py` | 2027-01-02 04:46 | 否 | 7.9 | 手动调用、新发布规则、双安装与 0.3.0-dev r1 包一致性（11 项） | 是 |
| `logs/001-baseline-test_release_package.log` | 2027-01-02 04:50 | 否 | 2.8 | 新增 `.pdb` 用例后首次运行：25 项通过 | 是 |
| `logs/001-baseline-test_release_publish.log` | 2027-01-02 04:50 | 否 | 4.5 | 发布流程测试首次运行：7 项中 4 项失败（测试假实现调用次数、标签预置与错误文案） | 是 |
| `logs/002-first-test_release_publish.log` | 2027-01-02 04:51 | 否 | 1.1 | 修正测试假实现与前置标签构造后 7 项通过 | 是 |
| `logs/003-code-test_description_guard.log` | 2027-01-02 04:52 | 否 | 0.1 | 代码完成后 description 护栏 16 项通过 | 是 |
| `logs/003-code-test_readme_check.log` | 2027-01-02 04:52 | 否 | 0.1 | 代码完成后 README 检查 16 项通过 | 是 |
| `logs/003-code-test_release_package.log` | 2027-01-02 04:52 | 否 | 0.1 | 代码完成后发布包 25 项通过 | 是 |
| `logs/003-code-test_release_publish.log` | 2027-01-02 04:52 | 否 | 0.1 | 代码完成后发布流程 7 项通过 | 是 |
| `logs/004-install-r1-pre.log` | 2027-01-02 04:56 | 否 | 0.6 | 安装 13 个文件到双目录并清理旧参考资料（入回收站） | 是 |
| `logs/005-skill-rules-first.log` | 2027-01-02 04:56 | 否 | 2.0 | 技能规则 11 项中仅候选包尚未生成 1 项失败 | 是 |
| `logs/006-install-package-r1.log` | 2027-01-02 04:56 | 否 | 0.6 | 生成 0.3.0-dev r1 候选包，31,826 字节，13 个文件一致 | 是 |
| `logs/007-skill-rules-r1.log` | 2027-01-02 04:56 | 否 | 0.1 | 候选包与安装完成后技能规则 11 项通过 | 是 |
| `logs/008-description-guard-r1.log` | 2027-01-02 05:08 | 否 | 0.1 | 最终 description 护栏 16 项通过 | 是 |
| `logs/009-readme-check-r1.log` | 2027-01-02 05:08 | 否 | 0.1 | 最终 README 检查 16 项通过 | 是 |
| `logs/010-release-package-r1.log` | 2027-01-02 05:08 | 否 | 0.1 | 最终发布包 25 项通过 | 是 |
| `logs/011-release-publish-r1.log` | 2027-01-02 05:08 | 否 | 0.1 | 最终发布流程 7 项通过 | 是 |
| `logs/012-skill-rules-r1.log` | 2027-01-02 05:08 | 否 | 0.1 | 最终技能规则、安装与候选包 11 项通过 | 是 |
| `logs/013-release-publish-r1-final.log` | 2027-01-02 05:13 | 否 | 6.9 | 测试假实现参数清理后出现 3 项 NameError；修复假实现参数后重跑 | 是 |
| `logs/014-release-publish-r1-final2.log` | 2027-01-02 05:13 | 否 | 0.1 | 修正测试假实现后发布流程 7 项通过 | 是 |
| `logs/015-description-guard-r1-final.log` | 2027-01-02 05:14 | 否 | 0.1 | 最终回归：description 护栏 16 项通过 | 是 |
| `logs/016-readme-check-r1-final.log` | 2027-01-02 05:14 | 否 | 0.1 | 最终回归：README 检查 16 项通过 | 是 |
| `logs/017-release-package-r1-final.log` | 2027-01-02 05:14 | 否 | 0.1 | 最终回归：发布包 25 项通过 | 是 |
| `logs/018-release-publish-r1-final.log` | 2027-01-02 05:14 | 否 | 0.1 | 最终回归：发布流程 7 项通过 | 是 |
| `logs/019-skill-rules-r1-final.log` | 2027-01-02 05:14 | 否 | 0.1 | 最终回归：技能规则、安装与候选包 11 项通过 | 是 |
| `logs/020-full-gate-before-commit.log` | 2027-01-02 05:15 | 否 | 0.5 | 提交前全套门禁通过：238 个文件、18 个压缩包、180 个 Markdown 698 条链接、Pylint 46 个 Python 与冒烟 | 是 |
| `logs/021-commit-release-pdb.log` | 2027-01-02 05:15 | 否 | 2.1 | 经门禁生成提交 4ffa071，提交说明为排除 PDB 与新版本草稿发布 | 是 |
