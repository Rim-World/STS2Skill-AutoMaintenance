# 源码说明

本目录保存 AutoUpdate 可安装技能的源码。初版版本为 0.4.0-dev，入口是 [mod-auto-update/SKILL.md](mod-auto-update/SKILL.md)。本机已通过 `TOOLS/scripts/sync-skill.ps1` 同步安装到双用户技能目录 `%USERPROFILE%\.dsh\skills\mod-auto-update` 与 `%USERPROFILE%\.agents\skills\mod-auto-update`；安装副本不属于代码仓库。当前修订候选包 r11 保留 r10 的规则：触发说明聚焦使用场景，覆盖维护或修复已有 mod、版本适配、修复缺陷或调整行为与只读查询；初始环境摘要与契约 SP-213 对齐；每个目标版本都准备可运行副本，已有同版本副本默认可用，直接复用，不补做试运行也不建立启动记录；只有新建副本时使用 `nomods` 完成只验证副本自身的简单启动试运行；不可用或试运行失败在最终汇报中说明。开工与两轮审阅仍执行历史资料核对和 P0/P1 定级校准。所有使用场景还执行「使用反馈」：留意技能自身的脚本错误、流程缺陷与改进机会，在最终汇报单列「技能反馈」并附证据；无发现写「无」，不擅自修改技能或自动上传，也不为寻找反馈额外审查技能。r11 为通过本地门禁 Pylint 4.2.1，显式补 `check=False`、收窄异常捕获并统一覆盖签名；三个内置工具的命令、参数与运行行为未变。

## 当前结构

```text
mod-auto-update/
  SKILL.md
  config.example.json
  references/
    runtime-copy.md
    review-and-report.md
  scripts/
    autoupdate.py
    autoupdate_lib/
      __init__.py
      cli.py
      config.py
      dependencies.py
      dependencies.json
      diffing.py
      github.py
      pck.py
      snapshots.py
      versions.py
```

## 运行

在技能目录执行：

```powershell
python scripts/autoupdate.py --help
python scripts/autoupdate.py snapshot check 0.115.0
python scripts/autoupdate.py diff 0.114.0 0.115.0 --mod-root "D:/Mod/STS2Mod-示例"
python scripts/autoupdate.py diff 0.114.0 0.115.0 --output "D:/path/to/new-report.txt"
python scripts/autoupdate.py deps check --root "D:/Mod/STS2Mod-示例"
```

本地配置默认位于 `%USERPROFILE%\.mod-auto-update\config.json`，也可以用 `--config` 或环境变量 `MOD_AUTO_UPDATE_CONFIG` 指定。字段说明见 [SKILL.md](mod-auto-update/SKILL.md) 和 [config.example.json](mod-auto-update/config.example.json)。

## 当前能力

- `snapshot check <版本>` 只读检查参考快照；`snapshot create <版本>` 从本机同版本游戏文件生成快照。
- `diff <旧版本> <新版本>` 比较两个完整快照的 `.cs` 文件、本地化键和资源路径；支持 `--mod-root` 静态文本筛选命中交集，也可用 `--output` 写出新的完整报告文件。
- `deps check --root <目录>` 汇总清单最低版本、工程引用（无条件属性后覆盖前、提示条件属性与 `Directory.Build.props`）、本机安装和 GitHub 上游版本（`gh` 非 404 失败自动回退匿名 HTTPS），分别呈现运行环境状态与工程包引用/清单声明相对上游的对比。
- `SKILL.md` 精简主入口，触发说明聚焦使用场景，按需路由到 `references/runtime-copy.md`（每个目标版本的可运行副本、已有同版本副本默认可用、只有新建副本时按授权新建并做 `nomods` 简单启动试运行、不建立启动记录、旧版存档降级提示、验证与收口「一式三份」部署区分）和 `references/review-and-report.md`（历史资料核对与 P0/P1 定级校准、返工最多 1 轮独立定向复核上限、用户裁剪口子、两份标准只读审阅提示词模板与详细汇报检查表）；所有使用场景都须单列技能反馈，报告脚本问题、流程问题或改进建议及证据，无发现写「无」，不擅自修改或自动上传；只为实际遇到的问题记录，不为找反馈额外审查，入口附虚构格式示例。
- 第一版不包含构建与测试编排、自动改写 mod 源码、自动决定兼容版本、自动执行审阅的门禁或发布流程。第四步是 Agent 执行的流程说明，不是新增命令或强制门禁。
- 第一版契约见 [6.SPEC/008-第一版工具契约.md](../6.SPEC/008-第一版工具契约.md)、[6.SPEC/009-版本差异与依赖检查契约.md](../6.SPEC/009-版本差异与依赖检查契约.md)、[6.SPEC/010-初始环境准备契约.md](../6.SPEC/010-初始环境准备契约.md) 和 [6.SPEC/011-审阅验证与文档收口契约.md](../6.SPEC/011-审阅验证与文档收口契约.md)，结构见 [5.SDD/008-第一版工具结构.md](../5.SDD/008-第一版工具结构.md)、[5.SDD/009-初版差异与依赖检查结构.md](../5.SDD/009-初版差异与依赖检查结构.md) 与 [5.SDD/010-维护审阅与文档收口流程.md](../5.SDD/010-维护审阅与文档收口流程.md)。

## 测试

- 测试用例、脚本、日志和真实补库产物位于 [8.TEST/0.4.0-dev](../8.TEST/0.4.0-dev/TEST_CASES.md)、[测试第二组](../8.TEST/0.4.0-dev/TEST_CASES-02.md)、[测试第三组](../8.TEST/0.4.0-dev/TEST_CASES-03.md)、[测试第四组](../8.TEST/0.4.0-dev/TEST_CASES-04.md)（门禁）、[测试第五组](../8.TEST/0.4.0-dev/TEST_CASES-05.md)（历史运行副本与审阅规则）、[测试第六组](../8.TEST/0.4.0-dev/TEST_CASES-06.md)（历史新建简单试运行与旧副本补做）、[测试第七组](../8.TEST/0.4.0-dev/TEST_CASES-07.md)（副本默认可用与取消启动记录）、[测试第八组](../8.TEST/0.4.0-dev/TEST_CASES-08.md)（技能使用反馈）与[测试第九组](../8.TEST/0.4.0-dev/TEST_CASES-09.md)（按 creator 审阅收束入口）。日志、工作目录和生成的快照只保存在本机，并在 TEST.md 登记。

## 状态

- 版本：0.4.0-dev（初版修订 11 / r11，待用户审阅；未发布 tag）
- 实现计划：[2.PLANS/007-S-第一版技能与快照工具.md](../2.PLANS/007-S-第一版技能与快照工具.md)、[2.PLANS/008-S-初版差异与依赖工具.md](../2.PLANS/008-S-初版差异与依赖工具.md)、[2.PLANS/009-S-初版补充运行副本准备.md](../2.PLANS/009-S-初版补充运行副本准备.md)（上一轮记录）、[2.PLANS/010-S-统一第一步初始环境准备.md](../2.PLANS/010-S-统一第一步初始环境准备.md)、[2.PLANS/011-S-补全审阅验证与文档收口流程.md](../2.PLANS/011-S-补全审阅验证与文档收口流程.md)、[2.PLANS/012-S-修复全面审计高价值问题.md](../2.PLANS/012-S-修复全面审计高价值问题.md)、[2.PLANS/014-S-修订运行副本与审阅定级规则.md](../2.PLANS/014-S-修订运行副本与审阅定级规则.md)、[2.PLANS/015-S-副本建立时强制简单试运行.md](../2.PLANS/015-S-副本建立时强制简单试运行.md)、[2.PLANS/016-S-副本默认可用与取消启动记录.md](../2.PLANS/016-S-副本默认可用与取消启动记录.md)、[2.PLANS/017-S-技能使用反馈.md](../2.PLANS/017-S-技能使用反馈.md)、[2.PLANS/018-S-按creator审阅收束技能入口.md](../2.PLANS/018-S-按creator审阅收束技能入口.md)
