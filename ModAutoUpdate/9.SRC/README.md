# 源码说明

本目录保存 AutoUpdate 可安装技能的源码。第一版版本为 0.4.0-dev，入口是 [mod-auto-update/SKILL.md](mod-auto-update/SKILL.md)。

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
      pck.py
      snapshots.py
```

## 运行

在技能目录执行：

```powershell
python scripts/autoupdate.py --help
python scripts/autoupdate.py snapshot check 0.115.0
```

本地配置默认位于 `%USERPROFILE%\.mod-auto-update\config.json`，也可以用 `--config` 或环境变量 `MOD_AUTO_UPDATE_CONFIG` 指定。字段说明见 [SKILL.md](mod-auto-update/SKILL.md) 和 [config.example.json](mod-auto-update/config.example.json)。

## 当前能力

- 已实现：`snapshot check <版本>` 只读检查参考快照；`snapshot create <版本>` 从本机同版本游戏文件生成快照。
- 尚未实现：版本差异工具、依赖检查工具、构建与测试编排、技能安装脚本或打包产物。
- 第一版契约见 [6.SPEC/008-第一版工具契约.md](../6.SPEC/008-第一版工具契约.md)，结构见 [5.SDD/008-第一版工具结构.md](../5.SDD/008-第一版工具结构.md)。

## 测试

测试用例、脚本、日志和真实补库产物位于 [8.TEST/0.4.0-dev](../8.TEST/0.4.0-dev/TEST_CASES.md)。日志、工作目录和生成的快照只保存在本机，并在 TEST.md 登记。

## 状态

- 版本：0.4.0-dev（开发中，未打包）
- 实现计划：[2.PLANS/007-S-第一版技能与快照工具.md](../2.PLANS/007-S-第一版技能与快照工具.md)
