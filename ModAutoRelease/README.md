# ModAutoRelease

ModAutoRelease 是《杀戮尖塔 2》已有 mod 的发布技能工程。它只由用户显式调用，模型不得自动触发。技能按固定顺序完成三件事：

1. 按用户指定目标版本，最小修改 `description/` 下中英文 `.md` 的当前支持版本号数字；脚本确保每个 `.md` 的改动只是数字且不超过 20 字节，其他问题只报告不修改。
2. 以修改后的 description 为底稿，创建或更新 GitHub 用的 `README.md`（中文）与 `README.en.md`（英文）；两者顶部互链，并补齐仓库结构、构建与所需环境、安装与使用、MITNC 1.0 许可证。重写时直接覆盖原文件，不生成备份，旧内容从目标仓库的 git 历史查看。
3. 核对运行包：zip 必须是单一顶层文件夹，解压后与游戏 `mods` 目录中已安装副本（排除 `.sts2-workshop-uploader/` 与 `.pdb`）逐字节一致。发布新版本时创建新标签和草稿 Release，上传后在线核对，只有核对通过才发布，发布后再回读。

技能使用目标 mod 已有的连接远端的本地 Git 仓库，不另建克隆或下载整仓归档。修改前检查工作区并 fetch；只有工作区干净且落后时才快进，有未提交改动、分叉或快进失败时保留现场并报告。修改后通过已有本地仓库提交并推送允许修改的文件。新版本标签也在本地仓库创建并推送；Release 的草稿、上传、发布与回读通过 `gh` 完成。

## 当前版本

- 版本：`0.3.0-dev`，候选包 r1。
- 技能源码：[9.SRC/mod-auto-release/SKILL.md](9.SRC/mod-auto-release/SKILL.md)
- 当前候选包：[mod-auto-release-0.3.0-dev-r1.zip](10.OUTPUT/mod-auto-release-0.3.0-dev-r1.zip)，31,826 字节，SHA-256 `D3CAAB44E76454549E81C9A53F7719C63D18B579368FAD9E9D764382F65970A2`。
- 已同步安装到 `%USERPROFILE%\.dsh\skills\mod-auto-release` 与 `%USERPROFILE%\.agents\skills\mod-auto-release`，两处各 13 个文件与源码一致。
- 候选包尚未经过用户实机验收。

## 技能入口

`SKILL.md` 头部设置 `disable-model-invocation: true` 与 `user-invocable: true`；该技能不会进入模型技能目录，只在用户显式调用后加载。在 DSH 中直接输入 `/mod-auto-release` 调用。技能说明见 [SKILL.md](9.SRC/mod-auto-release/SKILL.md)，参考资料如下：

- [description 规则](9.SRC/mod-auto-release/references/description规则.md)
- [README 规则](9.SRC/mod-auto-release/references/README规则.md)
- [发布包核对与发布](9.SRC/mod-auto-release/references/发布包核对与发布.md)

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
python scripts/release.py release publish --mod-root "<目标 mod 仓库>" --installed-mod "<已安装 mod 文件夹>" --notes-file "<更新说明>"
```

退出码：`0` 成功或核对通过，`1` 校验不通过，`2` 参数、文件、快照、`gh` 或网络等导致无法完成。工具只使用 Python 标准库，在线与发布操作使用本机 `gh`。完整说明见 [9.SRC/README.md](9.SRC/README.md)。

## 边界

- 不修改 LICENSE、manifest、源码、配置、`10.OUTPUT` 或 description 的非数字内容。
- 新版本必须使用新 tag 和新 GitHub Release；常规发布不得删除、替换旧 Release 的资产，也不得改变旧 tag。需要修正已发布内容时发布新版本。
- 发布包和核对基准排除 `.pdb`；压缩包内出现 `.pdb` 判失败。已安装副本中的 `.pdb` 保留，但不会被打包。
- 只有显式运行 `release publish` 才会写入 GitHub Release；`release check` 与 `release package` 不写远端。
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

- 已验证：75 项自动化测试全部通过（description 16、README 16、发布包 25、发布流程 7、技能规则与安装包 11），日志位于 `8.TEST/0.3.0-dev/logs/` 的 `015` 至 `019`。
- 已验证：源码、双安装目录与 0.3.0-dev r1 候选包 13 个文件逐字节一致。
- 已执行并验证：15 个曾含 `.pdb` 的 STS2Mod 仓库删除了全部旧 Release，并用本机已安装副本的当前版本发布了 15 个新 Release；每个都通过 `release publish` 的发布前草稿核对与发布后回读，以及独立的在线 `release check`。
- 已验证：清理后 18 个仓库共 26 个 Release、50 个公开附件，逐一下载检查后含 `.pdb` 的成员为 0；3 个从未含 `.pdb` 的仓库未改动。
- 未验证：游戏内运行；Steam 创意工坊发布；真实 mod 的 description 修改。
- 本轮没有修改 mod 源码、已安装副本或 README/description。

详细记录见 [排除 PDB 与公开 Release 重建核验](3.DOCS/006-T-排除PDB与公开Release重建核验.md) 与前几轮核验文档。

## 本地门禁

仓库使用本地 `pre-commit` 门禁，配置与 AutoUpdate 共用 `ModAutoUpdate/8.TEST/CI-CD`。纯文档走快速门禁；代码、脚本与压缩包改动走全套门禁。提交前先在本项目根目录运行 [TOOLS/scripts/sync-skill.ps1](TOOLS/scripts/sync-skill.ps1) 更新双安装目录与候选包（目标文件已存在时会拒绝打包）。
