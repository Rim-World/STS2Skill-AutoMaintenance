# 源码说明

本目录保存 AutoUpdate 可安装技能的源码。初版版本为 0.4.0-dev，入口是 [mod-auto-update/SKILL.md](mod-auto-update/SKILL.md)。本机已安装到用户级技能目录 `%USERPROFILE%\.dsh\skills\mod-auto-update`；安装副本不属于代码仓库。当前候选包把参考快照和可运行副本统一归入第一步初始环境准备；工具代码未变。

## 当前结构

```text
mod-auto-update/
  SKILL.md
  config.example.json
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
python scripts/autoupdate.py diff 0.114.0 0.115.0 --output "D:/path/to/new-report.txt"
python scripts/autoupdate.py deps check --root "D:/Mod/STS2Mod-示例"
```

本地配置默认位于 `%USERPROFILE%\.mod-auto-update\config.json`，也可以用 `--config` 或环境变量 `MOD_AUTO_UPDATE_CONFIG` 指定。字段说明见 [SKILL.md](mod-auto-update/SKILL.md) 和 [config.example.json](mod-auto-update/config.example.json)。

## 当前能力

- `snapshot check <版本>` 只读检查参考快照；`snapshot create <版本>` 从本机同版本游戏文件生成快照。
- `diff <旧版本> <新版本>` 比较两个完整快照的 `.cs` 文件、本地化键和资源路径；可用 `--output` 写出新的完整报告文件。
- `deps check --root <目录>` 汇总清单最低版本、工程引用、本机安装和 GitHub 上游版本，给出 `current`、`update_available`、`blocked` 或 `unknown`。
- `SKILL.md` 的第一步初始环境准备同时涵盖目标版本参考快照和按需使用的可运行副本：两者都先核对已有可用项，有则复用，没有才按各自规范准备；不新增复制命令，参考快照、解包目录和正式安装不能代替可运行副本。
- 第一版不包含构建与测试编排、自动改写 mod 源码、自动决定兼容版本、审阅门禁或发布流程。
- 第一版契约见 [6.SPEC/008-第一版工具契约.md](../6.SPEC/008-第一版工具契约.md)、[6.SPEC/009-版本差异与依赖检查契约.md](../6.SPEC/009-版本差异与依赖检查契约.md) 和 [6.SPEC/010-初始环境准备契约.md](../6.SPEC/010-初始环境准备契约.md)，结构见 [5.SDD/008-第一版工具结构.md](../5.SDD/008-第一版工具结构.md) 与 [5.SDD/009-初版差异与依赖检查结构.md](../5.SDD/009-初版差异与依赖检查结构.md)。

## 测试

测试用例、脚本、日志和真实补库产物位于 [8.TEST/0.4.0-dev](../8.TEST/0.4.0-dev/TEST_CASES.md) 与 [测试第二组](../8.TEST/0.4.0-dev/TEST_CASES-02.md)。日志、工作目录和生成的快照只保存在本机，并在 TEST.md 登记。

## 状态

- 版本：0.4.0-dev（初版，待用户审阅；未发布 tag）
- 实现计划：[2.PLANS/007-S-第一版技能与快照工具.md](../2.PLANS/007-S-第一版技能与快照工具.md)、[2.PLANS/008-S-初版差异与依赖工具.md](../2.PLANS/008-S-初版差异与依赖工具.md)、[2.PLANS/009-S-初版补充运行副本准备.md](../2.PLANS/009-S-初版补充运行副本准备.md)（上一轮记录）、[2.PLANS/010-S-统一第一步初始环境准备.md](../2.PLANS/010-S-统一第一步初始环境准备.md)
