# ModAutoRelease

ModAutoRelease 是《杀戮尖塔 2》已有 mod 的发布技能工程。它只由用户显式调用，模型不得自动触发。技能按固定顺序完成三件事：

1. 按用户指定目标版本，最小修改 `description/` 下中英文 `.md` 的当前支持版本号数字；脚本确保每个 `.md` 的改动只是数字且不超过 20 字节，其他问题只报告不修改。
2. 以修改后的 description 为底稿，创建或更新 GitHub 用的 `README.md`（中文）与 `README.en.md`（英文）；两者顶部互链，并补齐仓库结构、构建与所需环境、安装与使用、MITNC 1.0 许可证。重写时直接覆盖原文件，不生成备份，旧内容从目标仓库的 git 历史查看。
3. 核对 GitHub Release 上的 mod 压缩包：必须是单一顶层文件夹，解压后文件与游戏 `mods` 目录中已安装副本（排除 `.sts2-workshop-uploader/`）不多不少、逐字节一致。核对失败时，在用户显式调用发布流程的授权范围内，自动生成同名修复包、替换同名运行资产并在线复核。

## 当前版本

- 版本：`0.2.0-dev`，候选包 r2。
- 技能源码：[9.SRC/mod-auto-release/SKILL.md](9.SRC/mod-auto-release/SKILL.md)
- 当前候选包：[mod-auto-release-0.2.0-dev-r2.zip](10.OUTPUT/mod-auto-release-0.2.0-dev-r2.zip)，24,435 字节，SHA-256 `FA26A96851DC9503B779282CEA2FD7FBC79487EABA00C948AA8F1E1AFC19F28F`。
- 已同步安装到 `%USERPROFILE%\.dsh\skills\mod-auto-release` 与 `%USERPROFILE%\.agents\skills\mod-auto-release`，两处各 12 个文件与源码一致。
- 候选包尚未经过用户实机验收；已在真实 mod 上更新双语 README、只读核对 description 和修复发布包，未修改真实 mod 的 description 或源码。

## 技能入口

`SKILL.md` 头部设置 `disable-model-invocation: true` 与 `user-invocable: true`；该技能不会进入模型技能目录，只在用户显式调用后加载。在 DSH 中直接输入 `/mod-auto-release` 调用。技能说明见 [SKILL.md](9.SRC/mod-auto-release/SKILL.md)，参考资料如下：

- [description 规则](9.SRC/mod-auto-release/references/description规则.md)
- [README 规则](9.SRC/mod-auto-release/references/README规则.md)
- [发布包核对与修复](9.SRC/mod-auto-release/references/发布包核对与修复.md)

## 工具命令

在技能目录运行：

```powershell
python scripts/release.py --version
python scripts/release.py description snapshot --mod-root "<目标 mod 仓库>"
python scripts/release.py description check --mod-root "<目标 mod 仓库>"
python scripts/release.py readme check --mod-root "<目标 mod 仓库>"
python scripts/release.py release check --mod-root "<目标 mod 仓库>" --installed-mod "<mods 下的已安装 mod 文件夹>"
python scripts/release.py release check --zip-file "<本地 zip>" --installed-mod "<已安装 mod 文件夹>"
python scripts/release.py release package --installed-mod "<已安装 mod 文件夹>" --output "<新 zip 路径>"
```

退出码：`0` 成功或核对通过，`1` 校验不通过，`2` 参数、文件、快照、`gh` 或网络等导致无法完成。工具只使用 Python 标准库，在线核对使用本机 `gh`。完整说明见 [9.SRC/README.md](9.SRC/README.md)。

## 边界

- 不修改 LICENSE、manifest、源码、配置、`10.OUTPUT` 或 description 的非数字内容。
- 用户显式调用发布流程时，视为已预先授权替换本次选定的同名运行资产，不再逐次确认；不得替换源码包或其他资产，不得删除资产或改变 tag。用户明确只要求核对时只报告。
- README 直接重写，不生成备份或旧版副本。
- 不修改 Steam 创意工坊；工坊描述由用户手动发布。
- 核对发布包只证明与已安装副本逐字节一致，不等于游戏内实际运行测试。

## 目录与文档

| 位置 | 内容 |
|---|---|
| [1.PRD](1.PRD/PRD.md) | 需求与验收标准 |
| [2.PLANS](2.PLANS/PLANS.md) | 施工计划 |
| [3.DOCS](3.DOCS/DOCS.md) | 调研与核验记录 |
| [4.ADR](4.ADR/ADR.md) | 技术取舍 |
| [5.SDD](5.SDD/SDD.md) | 设计 |
| [6.SPEC](6.SPEC/SPEC.md) | 对外行为规范 |
| [7.ChangeLog](7.ChangeLog/ChangeLog.md) | 版本日志 |
| [8.TEST](8.TEST/TEST.md) | 测试文件与日志登记 |
| [9.SRC](9.SRC/README.md) | 技能源码、README 与 CHANGELOG |
| [10.OUTPUT](10.OUTPUT/OUTPUT.md) | 候选包登记 |
| [TOOLS](TOOLS/TOOLS.md) | 自写安装与打包脚本 |
| [TMP](TMP/TMP.md) | 临时文件登记 |

## 验证状态

- 已验证：65 项自动化测试全部通过（description 16、README 16、发布包与资产选择 23、技能规则与包一致性 10）。
- 已验证：源码、双安装目录与 0.2.0-dev r2 候选包 12 个文件逐字节一致。
- 已验证：真实目标仓库 `STS2Mod-Character-Mod-Isolation` 的 description 未改动；双语 README 通过结构检查并提交到远端，远端文件哈希与本地一致。
- 已验证：`v0.5.8` 的在线核对先失败于散文件布局；同名修复包离线通过后上传来覆盖该运行资产，随后在线复核通过。README 提交为 `c5fd346e409bc05d8e8f582016b42af4eea98887`。
- 已验证：DSH 手动入口的源码声明、`/mod-auto-release` 说明、双安装副本和规则测试通过；未在当前界面实际键入命令。
- 未验证：真实 mod 的 description 修改；游戏内运行；Steam 创意工坊发布。
- 未执行：独立审阅；本轮未启动子代理。

详细记录见 [目标仓库试跑与 DSH 调用核验](3.DOCS/003-T-目标仓库试跑与DSH调用核验.md)、[发布技能修订核验](3.DOCS/002-T-发布规则修订核验.md) 与 [上一版调研核验](3.DOCS/001-T-发布技能调研与核验.md)。

## 本地门禁

仓库使用本地 `pre-commit` 门禁，配置与 AutoUpdate 共用 `ModAutoUpdate/8.TEST/CI-CD`。纯文档走快速门禁；代码、脚本与压缩包改动走全套门禁。提交前先在本项目根目录运行 [TOOLS/scripts/sync-skill.ps1](TOOLS/scripts/sync-skill.ps1) 更新双安装目录与候选包（目标文件已存在时会拒绝打包）。
