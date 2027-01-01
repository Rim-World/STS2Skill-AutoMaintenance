# 排除 PDB 与公开 Release 重建核验

| 项目 | 内容 |
|---|---|
| 类型 | T，任务核验与经验 |
| 验证时间 | 2027-01-02 04:35 至 05:16（北京时间） |
| 验证版本 | ModAutoRelease 0.3.0-dev，候选包 r1；ModAutoUpdate 0.4.0-dev r12 保持不变 |
| 依据 | 用户 prompt 0008；[需求 001](../1.PRD/001-发布技能需求.md) RQ-012 至 RQ-014；[计划 005-S](../2.PLANS/005-S-排除PDB并重建新版本发布.md)；[ADR-008](../4.ADR/008-新版本先建草稿核对再发布.md)、[ADR-009](../4.ADR/009-运行发布包排除PDB调试符号.md) |

## 1. 结论

- 发布技能已排除 `.pdb`，并改为“新标签 → 草稿 Release → 上传 → 发布前在线核对 → 发布 → 发布后回读”。
- 15 个曾含 `.pdb` 附件的 STS2Mod 仓库已删除全部 23 个旧 Release（共 46 个附件），并按本机已安装副本的当前版本各发布 1 个新 Release（共 15 个运行包）。
- 另外 3 个从未含 `.pdb` 附件的仓库未改动；清理后 18 个仓库共 26 个 Release、50 个公开附件，逐一下载检查后含 `.pdb` 的附件为 0。
- 未做游戏内运行验证；“与已安装副本逐字节一致”和“游戏内运行”仍然分开记录。

## 2. 盘点

- 清理前 18 个公开仓库共 34 个 Release、81 个附件。24 个附件含 `.pdb`，共 27 个 `.pdb` 成员：21 个运行包各 1 个，3 个源码包各 2 个。
- 含 `.pdb` 附件的 15 个仓库共有 23 个 Release、46 个附件；另外 3 个仓库（角色模组隔离、棱彩宝石过滤、Stats the Spire）共 11 个 Release、35 个附件，均不含 `.pdb`。
- 本机已安装目录中有 14 个含 `.pdb`。15 个受影响仓库中的「重做达弗」当前版本没有 `.pdb`，只有历史 `v1.0.0` Release 含 `.pdb`。
- 公开最新运行包与本机安装副本对比：4 个仓库本机版本号更高（杂耍计数 1.0.1、死亡收割 1.1.0、尸爆术替换 1.1.0、回调火箭飞拳 1.1.0）；奥斯提受击判定与幻影杀手的版本号相同但 DLL/JSON 内容不同。其余安装副本与旧运行包在排除 `.pdb` 后一致。
- 18 个本地 mod 仓库均没有已跟踪的 `.pdb`；16 个 `.gitignore` 含 `*.pdb`，「角色模组屏蔽」与「优化棱彩宝石」没有这一行，但它们忽略 `bin/`、`obj/` 等构建目录，历史也从未跟踪 `.pdb`。本轮未修改这两个 mod 仓库的 `.gitignore`。
- 清理前元数据保存在被忽略的 `ModAutoRelease/TMP/0.3.0-dev/release-inventory-before-cleanup.json`。

## 3. 发布技能修改

- `package_check.py`：运行文件和核对基准排除任意层级的 `.pdb`（不区分大小写）；打包输出报告排除数量；zip 内出现 `.pdb` 按多余文件失败。
- `release_publish.py` 与 `release publish`：从已安装清单读取版本；默认新标签 `v<版本>`；本地或远端已有同名标签时失败；先建草稿并上传，再下载资产核对，核对通过后发布并再次下载回读。发布前失败会删除本次草稿与本次标签；发布后回读失败保留已公开 Release 并报告。
- `github_release.py`：新增通过 `gh api` 创建草稿、上传到 `uploads.github.com`、下载、发布与删除草稿；读取类命令补了非交互环境变量。
- `SKILL.md` 与《发布包核对与发布》改为新版本发布流程；旧版原地同名替换规则废止，`release check` 与 `release package` 保持只读或只生成本地文件。

## 4. 公开资产重建

- 对 15 个仓库逐一确认本地 `main` 与远端 `main` 同一提交；删除全部旧 Release 后，删除本地与远端的当前版本标签（若存在），再运行已安装的 `release publish` 重建新标签并发布。
- 13 个仓库的当前版本标签在旧状态已存在，已按当前提交重建；杂耍计数 `v1.0.1`、死亡收割 `v1.1.0` 是新建标签。其他历史版本的标签保留，对应旧 Release 附件已删除。
- 新 Release 只上传 1 个运行包，不含手工源码包；源码仍可从 GitHub 标签页自动生成的源码归档获取。同版本仓库的旧 Release 正文保留并追加本次重新打包说明；4 个版本号更高的仓库使用仓库 CHANGELOG 中对应版本的记录，空正文仓库用清单描述补齐。
- 删除与发布过程记录在被忽略的 `ModAutoRelease/TMP/0.3.0-dev/migration-run.log`；执行脚本为同目录的 `migrate_public_releases.py`。

| 仓库 | 新标签 | 运行包 | 字节数 | SHA-256 |
|---|---|---|---:|---|
| STS2Mod-Juggling-Counter | v1.0.1 | `JugglingCounterMod.v1.0.1.zip` | 174,145 | `A50B361724666A5F41D0BE6CF7F43A4EB37844A9FB9E86B44FC69E9C41446D1D` |
| STS2Mod-Osty-Damage-Detection-Modification | v1.0 | `OstyDamageDetectionMod.v1.0.zip` | 276,027 | `D6EF85E72B600ACCE1438CB9EE301D0B16250055849B3766EC9C0F3FB206C340` |
| STS2Mod-Redesign-Darv | v1.3.0 | `DarvRelicPoolMod.v1.3.0.zip` | 657,116 | `471CA4C15207E39DA6C090D095D40817B79C30C4366C3744AEBA463FB23F4D2F` |
| STS2Mod-Replace-Iteration-with-Evolve | v1.0 | `EvolveReplacementMod.v1.0.zip` | 1,118,622 | `308FE6B176037530DC86DF76A81F2B84E2C933FA67C21366E6892B0781AE54D1` |
| STS2Mod-Replace-NotYet-with-Reaper | v1.1.0 | `ReaperReplacementMod.v1.1.0.zip` | 1,378,401 | `D0CFF202C616607CCF2257B5EACE19C5A3BF41A26C5CAEA15493F874B7E68AFC` |
| STS2Mod-Replace-Outbreak-with-CorpseExplosion | v1.1.0 | `CorpseExplosionReplacementMod.v1.1.0.zip` | 1,806,352 | `E2384F2338F3D29866B679B994A8B9E111073AFFEAB224741BC085E02249D850` |
| STS2Mod-Replace-STS2-CalculatedGamble-with-STS1 | v1.0 | `CalculatedGambleReplacementMod.v1.0.zip` | 862,084 | `021726AB3C7FC4E6C0ADB06835A491D368F7485C299A4BCED20B280FBE617D59` |
| STS2Mod-Replace-STS2-Scrawl-with-STS1 | v1.0 | `ScrawlReplacementMod.v1.0.zip` | 1,579,646 | `C515ECB6D8721179F16B35F9BA71439644FBD8EA3F559EAFE5A2ADCC7204D3B6` |
| STS2Mod-Replace-Scavenge-with-Recycle | v1.1 | `RecycleReplacementMod.v1.1.zip` | 1,062,318 | `3FC0F0848F8186B3955379A862DFA8A7A4D32A4458314A14A1521A079169062F` |
| STS2Mod-Replace-ShadowStep-with-PhantasmalKiller | v1.0 | `PhantomKillerMod.v1.0.zip` | 1,200,614 | `5A869C850BDF70D1650AAC47C72C0981F9CC7DF7208CD768724DF41EBEE78F17` |
| STS2Mod-Revert-Brightest-Flame | v1.1.3 | `RevertBrightestFlame.v1.1.3.zip` | 229,086 | `3FBBDB94246274F512D8521E67B1CBBC7F752666850514E60EDCA15AD7401B8C` |
| STS2Mod-Revert-Diamond-Diadem | v1.0.0 | `RevertDiamondDiadem.v1.0.0.zip` | 93,477 | `FC4687CDD71B6A1E8237D268A0C5E5BA154FA41EA98481F17A34AB7A0699E6F9` |
| STS2Mod-Revert-Rocket-Punch | v1.1.0 | `RevertRocketPunch.v1.1.0.zip` | 248,682 | `59FAB5AD1415DC11ACE58F86E4DD0834D8B06A36C4D80D35FE62FDEA5848582E` |
| STS2Mod-Revert-Synchronize | v1.2.2 | `RevertSynchronize.v1.2.2.zip` | 251,108 | `8DE976C1317F5D73A5914F22D55859E2067E416EF74AF4210A8085F9E2D136B8` |
| STS2Mod-Revert-Sealed-Throne | v1.0 | `RevertTheSealedThrone.v1.0.zip` | 413,290 | `AA8C032EC30E2494A55CB308099024951987FD901D6793E962FAE7DF2D3410C6` |

## 5. 验证

- 自动化测试 75 项全部通过：description 16、README 16、发布包 25、发布流程 7、技能规则与安装包 11；最终日志 `015` 至 `019`（位于 `ModAutoRelease/8.TEST/0.3.0-dev/logs/`）。
- 15 个新 Release 均经过 `release publish` 的发布前草稿核对和发布后回读；随后逐个运行独立 `release check --tag ... --asset ...`，15 次均退出码 0，确认压缩包布局、文件集合与安装副本逐字节一致。
- 全量公开附件检查通过：18 个仓库、50 个附件全部下载或读取；所有 zip 成员中 `.pdb` 数量为 0；15 个新包全部与已安装副本一致。汇总保存在 `ModAutoRelease/TMP/0.3.0-dev/verification-after-cleanup.json`。
- 3 个未授权改动的仓库（角色模组隔离、棱彩宝石过滤、Stats the Spire）的 Release id、附件 id、大小与摘要与清理前清单完全一致。
- 源码、双安装目录与 `mod-auto-release-0.3.0-dev-r1.zip` 的 13 个文件逐字节一致；候选包 31,826 字节，SHA-256 `D3CAAB44E76454549E81C9A53F7719C63D18B579368FAD9E9D764382F65970A2`。
- 本地全套门禁在提交前通过：暂存快照 238 个文件、18 个压缩包，全量隐私与 180 个 Markdown 的 698 条相对链接通过，Pylint 检查 46 个 Python 文件、2 个 JSON、2 个 PowerShell 与命令行冒烟通过；提交 `4ffa0716accee656fe051889c7e54af5f0be1b4e`（日志 `020`、`021`）。

## 6. 限制与经验

- 删除的旧 Release 资产未做二进制备份；清理前只保留元数据清单（名称、大小、摘要、正文）。非当前版本的历史标签保留，当前版本标签按当前提交重建；GitHub 自动生成的源码归档可用，旧运行包若要恢复只能重新构建。
- 未修改任何 mod 源码、manifest、已安装副本、description 或 README；未启动游戏，未验证实际加载与玩法，未上传 Steam 创意工坊。
- 2 个 mod 仓库的 `.gitignore` 仍没有显式 `*.pdb` 行；虽然当前没有已跟踪 `.pdb`，后续如有需要应给这两个仓库补规则并正常提交。
- 上一次任务的 GitHub 旧对象与缓存清理已按用户决定不再处理；本轮没有再次删除仓库或更改可见性。
- 发布接口的资产上传必须使用 `uploads.github.com` 的完整 URL；普通 API 主机的资产上传接口返回 404。该问题在首次真实发布前经临时草稿测试发现并修正。
