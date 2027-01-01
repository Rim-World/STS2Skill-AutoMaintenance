# ModAutoUpdate 迭代审阅与改进报告

| 项目 | 内容 |
|---|---|
| 类型 | R，项目审查与迭代改进报告 |
| 审阅时间 | 2027-01-02 00:45（北京时间） |
| 审阅对象 | `ModAutoUpdate` `0.4.0-dev`（r11 候选基线，提交 `6375496`） |
| 审阅范围 | 全部 32 份历史用户 prompt、入口 [SKILL.md](../9.SRC/mod-auto-update/SKILL.md) 与两份参考文档、全部 Python 工具源码、本地 `pre-commit` 门禁与 `.pylintrc`、同步安装脚本、双目录安装副本与 `10.OUTPUT`、上级 `Mod/AGENTS.md`、`STS2-Runtimes/README.md`、本机 18 个活跃 `STS2Mod-*` 仓库现状，以及外部同类技能与 C# Mod 工具链实践 |
| 审阅方式 | 只读源码审阅、历史 prompt 与契约交叉核对、18 个本地活跃 mod 仓库与已安装目录只读扫描、双安装目录哈希比对、外部参考调研；未修改业务代码、未运行 `unittest`、未执行真实 mod 维护闭环与游戏实机测试 |

## 结论摘要

相比上一轮全面审计（[009-R](009-R-ModAutoUpdate全面审计报告.md)，r4 基线），r5 至 r11 已扎实解决了上一轮识别的 9 项高价值问题（`gh` 失败回退匿名 REST、工程包引用对比、`.csproj` 属性覆盖顺序、`diff --mod-root` 筛选、PCK 版本校验、运行副本与交付口径衔接、beta 停用旧版检查点、返工上限与裁剪口子、渐进式披露拆分与双目录安装），并接入了基于 Pylint 4.2.1 的本地两档 `pre-commit` 门禁与「技能使用反馈」机制。本机 `.dsh/skills/mod-auto-update` 与 `.agents/skills/mod-auto-update` 均与 `9.SRC/mod-auto-update` 的 15 个文件逐字节一致。

结合最新历史 prompt、18 个本地活跃 mod 的真实工程配置、本地门禁实现以及外部同类实践，本次审阅识别出 **9 项高价值问题与改进空间**（4 项高优先级、4 项中优先级、1 项低优先级）：最紧迫的是 `SKILL.md` 仍残留真实本机用户路径且已打入 `r11.zip`、部分 mod 的 `.csproj` 存在构建后自动覆盖正式游戏目录的陷阱、`deps check` 尚未覆盖可变工坊直引漂移与清单 `version` 字段，以及整套修改闭环仍缺少真实实战验证。

- **已确认事实**：以下全部发现均基于本仓库源码行号、历史文档与 18 个本地活跃 mod 仓库的只读扫描结果核实。
- **未验证范围**：未执行 `autoupdate.py` 命令，未运行 `8.TEST/0.4.0-dev/` 下的 97 项自动化测试，未在真实 `STS2Mod-*` 仓库执行修改闭环，也未启动游戏。
- **已核实的历史未确认项**：`009-R` 曾标记父级 `Mod/AGENTS.md` 中的 `Jmclib` 未确认；本次只读扫描全部 18 个活跃 `STS2Mod-*` 清单确认，当前 5 个依赖 `STS2-RitsuLib`，13 个无第三方基础 mod 依赖，没有任何活跃 mod 引用 `Jmclib` 或 `BaseLib`。

## 问题与改进总览

| 编号 | 类别 | 优先级 | 标题 | 关键位置 |
|---|---|---|---|---|
| U-01 | 隐私与门禁 | 高 | `SKILL.md` 仍残留真实本机用户目录路径，并已打包进 `r11.zip` | `9.SRC/mod-auto-update/SKILL.md:141,143`、`8.TEST/CI-CD/gate.py:21,300` |
| U-02 | 工程安全陷阱 | 高 | 部分 mod 的 `.csproj` 在构建后默认覆盖正式游戏 `mods/` 目录，与验证阶段隔离规则冲突 | `9.SRC/mod-auto-update/SKILL.md:133`、`references/runtime-copy.md:40-41` |
| U-03 | 工具能力缺口 | 高 | `deps check` 遗漏可变工坊 DLL 直引漂移、清单 `version` 字段与字符串依赖格式 | `scripts/autoupdate_lib/dependencies.py:500-555,663-678` |
| U-04 | 验证与门禁对称性 | 高 | 第四步修改闭环仍未在真实 mod 上端到端验证，且公共门禁漏检 `release.py` 冒烟 | `8.TEST/CI-CD/gate.py:577-610`、`3.DOCS/017-T`、`3.DOCS/018-T` |
| U-05 | 工具增强（对标同类） | 中 | `diff` 停留在文件哈希与纯文本正则筛选，缺少 C# 符号与 Harmony 目标级差异 | `scripts/autoupdate_lib/diffing.py:161,404-465` |
| U-06 | 环境协同缺口 | 中 | 第一步「可运行副本」与收口「一式三份」部署缺少只读自检命令 | `9.SRC/mod-auto-update/SKILL.md:46-59`、`config.example.json` |
| U-07 | 代码健壮性 | 中 | `github.py` 硬编码版本号且 `/releases/latest` 会跳过预发布版本；失败 `.staging/` 无清理提示 | `scripts/autoupdate_lib/github.py:132,200,230`、`snapshots.py` |
| U-08 | 产物与测试治理 | 中 | `10.OUTPUT/` 已堆积 11 个候选包，与 `AGENTS.md` 保留三版规则偏离；`TEST.md` 登记负担过重 | `10.OUTPUT/OUTPUT.md`、`8.TEST/TEST.md`、`AGENTS.md` |
| U-09 | 文档一致性 | 低 | 父级 `Mod/AGENTS.md` 存档与 `Jmclib` 描述滞后，入口存在一处小格式瑕疵 | `9.SRC/mod-auto-update/SKILL.md:38`、父级 `Mod/AGENTS.md` |

## 详细发现与改进建议

### U-01：`SKILL.md` 仍残留真实本机用户目录路径，并已打包进 `r11.zip`

- **级别**：高（公开仓库与分发包中的隐私路径泄露，且暴露门禁盲区）
- **位置**：[SKILL.md](../9.SRC/mod-auto-update/SKILL.md#L141-L143)、[gate.py](../8.TEST/CI-CD/gate.py#L21-L31) 与 [gate.py](../8.TEST/CI-CD/gate.py#L300-L318)、[mod-auto-update-0.4.0-dev-r11.zip](../10.OUTPUT/mod-auto-update-0.4.0-dev-r11.zip)
- **现象与原因**：
  1. `SKILL.md` 第 141 行与第 143 行的命令速查示例仍写着带本机真实用户目录名的绝对路径（形如 `C:/Users/<真实用户名>/Desktop/Mod/STS2Mod-示例`）。本次只读核查确认该路径同时存在于 `9.SRC/mod-auto-update/SKILL.md`、双安装目录以及公开入库的 `mod-auto-update-0.4.0-dev-r11.zip` 内。
  2. 对比 `ModAutoRelease`（见 [004-T](../../ModAutoRelease/3.DOCS/004-T-本地仓库同步与技能背景修订核验.md)），`ModAutoRelease` 在打包 r3 时专门拦截了含真实用户路径的首批包并改用 `%USERPROFILE%`，但 `ModAutoUpdate` 的历史遗留行一直未被检出。
  3. 根因在于 `gate.py` 的 `check_privacy` 只扫描 `git diff --cached` 的新增/修改行，且 `SKIP_DIFF_SUFFIXES` 跳过了 `.zip` 文件，导致既有的 `9.SRC` 泄露和 `10.OUTPUT/*.zip` 内部文本都不会被门禁拦截。
- **改进建议**：
  1. 将 `SKILL.md` 第 141、143 行改为 `%USERPROFILE%/Desktop/Mod/STS2Mod-示例` 或 `<目标 mod 仓库>`。
  2. 在 `gate.py` 全套模式或 `sync-skill.ps1` 打包校验阶段，增加对 `9.SRC/` 全部文本文件以及新暂存 `10.OUTPUT/*.zip` 内部文本文件的全量隐私路径扫描，防止已打包成品再次夹带本机用户名。

### U-02：部分 mod 的 `.csproj` 在构建后默认覆盖正式游戏 `mods/` 目录，与验证阶段隔离规则冲突

- **级别**：高（在真实维护中极易静默违反「验证阶段不改正式游戏目录」硬约束）
- **位置**：[SKILL.md](../9.SRC/mod-auto-update/SKILL.md#L133)、[runtime-copy.md](../9.SRC/mod-auto-update/references/runtime-copy.md#L40-L41)；对照 `STS2Mod-优化棱彩宝石/9.SRC/PrismaticGemFilter.csproj` 与 `STS2Mod-角色mod屏蔽/9.SRC/CharacterModIsolation.csproj`
- **现象与原因**：
  1. 技能在 `runtime-copy.md` 明确要求验证阶段只把构建产物放入对应运行副本的 `game/mods/`，不得为了中间试错覆盖正式游戏目录；`SKILL.md` 的「STS2 已知坑」目前只提醒了 `build.ps1` 可能写死安装目录。
  2. 本次扫描全部 18 个活跃 mod 的 `.csproj` 发现，`PrismaticGemFilter.csproj` 与 `CharacterModIsolation.csproj` 均内置了 `Target Name="CopyModToGame" AfterTargets="Build"`，且 `<CopyModOnBuild>` 默认为 `true`、`<ModOutputDir>` 默认指向 `C:\Game\Steam\steamapps\common\Slay the Spire 2\mods\<Mod>\`。只要 Agent 在验证阶段直接运行 `dotnet build`，MSBuild 就会静默覆盖用户的正式游戏目录。
  3. 此外，不同仓库的游戏目录 MSBuild 属性名并不统一：`PrismaticGemFilter` 和 `CharacterModIsolation` 使用 `Sts2Dir`，`STS2Mod-Stats The Spire` 使用 `STS2GameDir`，`DarvRelicPoolMod` 和 `RevertDiamondDiadem` 使用 `Sts2Path`。
- **改进建议**：
  1. 在 `SKILL.md` 的「STS2 已知坑」和 `references/runtime-copy.md` 第 5 节补充明确提醒：执行 `dotnet build` 前必须检查 `.csproj` 是否含 `AfterTargets="Build"` 的自动部署目标，验证阶段必须显式传入 `/p:CopyModOnBuild=false` 或将 `/p:ModOutputDir`、`/p:Sts2Dir` / `/p:STS2GameDir` / `/p:Sts2Path` 覆盖为目标运行副本路径。
  2. 可在 `autoupdate.py` 中增加只读工程预检输出（例如并入 `deps check` 或新增 `preflight`），自动列出 `.csproj` 中的自动部署目标和覆盖属性名，避免 Agent 每次人工翻 XML 漏看。

### U-03：`deps check` 遗漏可变工坊 DLL 直引漂移、清单 `version` 字段与字符串依赖格式

- **级别**：高（已在 r9 与 r10 真实只读测试中暴露的工具盲区）
- **位置**：[dependencies.py](../9.SRC/mod-auto-update/scripts/autoupdate_lib/dependencies.py#L500-L555) 与 [dependencies.py](../9.SRC/mod-auto-update/scripts/autoupdate_lib/dependencies.py#L663-L678)；对照 [017-T](017-T-技能入口收束与只读测试核验.md#L47) 与 `STS2Mod-角色mod屏蔽/9.SRC/tools/check-ritsu-version.ps1`
- **现象与原因**：
  1. **可变工坊直引未告警**：`dependencies.py` 的 `outdated_compile_refs` 仅检查 `ref.kind == "package"`（NuGet 包），完全跳过 `ref.kind == "assembly"`（`<Reference HintPath=...>`）。而 `STS2Mod-优化棱彩宝石` 和 `STS2Mod-角色mod屏蔽` 均通过 `HintPath` 直接引用可变工坊目录 `workshop/content/2868840/3747602295/compat/.../STS2-RitsuLib.dll`。工坊自动升级后，重建会静默链接新版本 DLL，导致产物依赖版本与 `mod_manifest.json` 声明的 `min_version` 发生漂移——`STS2Mod-角色mod屏蔽` 已为此在自身仓库内手写了 `tools/check-ritsu-version.ps1 -FailOnNewer`，但 `autoupdate.py` 尚未吸收这一经验。
  2. **忽略清单 `version` 字段**：本次扫描 18 个活跃 mod 发现，`STS2Mod-回调头冠`（`RevertDiamondDiadem.json`）和 `STS2Mod-达弗修改`（`DarvRelicPoolMod.json`）在 `dependencies` 对象中同时声明了 `min_version` 和 `version`，但 `_manifest_dependency_facts` 只读取 `min_version`，若后续两字段不一致，工具不会发现。
  3. **不兼容旧字符串依赖写法**：STS2-RitsuLib 文档与早期分支存在 `"dependencies": ["STS2-RitsuLib"]` 的字符串数组格式；当前 `dependencies.py` 第 519 行遇到非对象元素直接报解析错误。
  4. **未读取已构建产物引用**：如 `017-T` 所记，`deps check` 目前不核对 `mods/` 或 `bin/` 下已构建 DLL 的实际程序集引用版本，静态配置与实际二进制是否一致仍需手工补查。
- **改进建议**：
  1. 在 `dependencies.py` 中对指向 `workshop/content/` 且未锁版本的 `assembly` 引用单独输出「可变工坊直引漂移提示」，并比对该工坊目录当前 `mod_manifest.json` 版本与目标 mod 的 `min_version`（高于声明下限时给出显式提醒）。
  2. 同步解析并报告 `dependencies[]` 中的 `version` 字段（若与 `min_version` 不同则标出），并对字符串形式的依赖条目按「无最低版本声明的依赖 ID」兼容解析。
  3. 若需进一步闭环，可借用极轻量的 .NET/PowerShell 单行反射（`MetadataLoadContext` 或 PE 元数据读取）补充读取目标已构建 `.dll` 的 `AssemblyRef` 版本。

### U-04：第四步修改闭环仍未在真实 mod 上端到端验证，且公共门禁漏检 `release.py` 冒烟

- **级别**：高（从 `009-R` 延续至今的核心验证缺口与 monorepo 门禁不对称）
- **位置**：[gate.py](../8.TEST/CI-CD/gate.py#L577-L610)、[017-T](017-T-技能入口收束与只读测试核验.md#L48)、[018-T](018-T-门禁Pylint替换核验.md#L39)
- **现象与原因**：
  1. 截至 r11，`ModAutoUpdate` 已累计 97 项单元测试与 2 条只读行为测试，但完整的第四步（修改施工 → 快速自检 → 独立 diff 审阅 → 修 P0/P1 → 最终验证 → 独立整体审阅 → 返工上限 → 独立文档收口 →「一式三份」部署 → 详细汇报）仍未在任何真实 `STS2Mod-*` 仓库上走过一遍。
  2. 规则测试（`test_skill_revision_rules.py`）大量使用中文子串精确匹配，导致 `017-T` 与 `ModAutoRelease/004-T` 多次出现「规则含义没变、仅措辞略调就红灯」的脆弱维护成本。
  3. 本仓库以 `ModAutoUpdate/8.TEST/CI-CD` 作为整个 monorepo 的 `core.hooksPath`，但 `gate.py` 的 `check_cli_smoke` 只验证 `autoupdate.py --version`，没有顺带冒烟检查 `ModAutoRelease/9.SRC/mod-auto-release/scripts/release.py --version`。
- **改进建议**：
  1. 在下一次真实游戏版本更新（或低风险 bug 修复）时，选取 1 个有 `STS2-RitsuLib` 依赖的 mod（例如 `STS2Mod-优化棱彩宝石`）和 1 个无依赖小 mod，实际跑通一次完整四步维护闭环，并用本次新加的「技能反馈」收集真实摩擦点。
  2. 将 `ModAutoRelease/9.SRC/mod-auto-release/scripts/release.py --version` 纳入 `gate.py` 的 `check_cli_smoke`。
  3. 参考外部 Agent Skills 评测实践（见下文对标节），逐步用「正例触发 + 反例不触发 + 工具调用与输出结构断言」替代脆弱的文档子串断言。

### U-05：`diff` 停留在文件哈希与纯文本正则筛选，缺少 C# 符号与 Harmony 目标级差异

- **级别**：中（显著影响大版本适配时的定位信噪比与隐蔽破坏性变更检出率）
- **位置**：[diffing.py](../9.SRC/mod-auto-update/scripts/autoupdate_lib/diffing.py#L161-L179) 与 [diffing.py](../9.SRC/mod-auto-update/scripts/autoupdate_lib/diffing.py#L404-L465)
- **现象与原因**：
  1. `_compare_sources` 仅对反编译 `.cs` 文件做整文件 SHA-256 对比，`_source_matches_mod` 仅判断文件名词干是否出现在目标 mod 的标识符集合中。
  2. 这会带来两类偏差：一是注释、格式或无关私有方法改动会把大文件标成 `[变化]`，产生噪声；二是如果目标 mod 通过 `[HarmonyPatch(typeof(X), "MethodName")]`、`AccessTools.Method` 或基类继承依赖某方法签名，纯文件名交集无法直接指出「哪个被 Patch 的方法签名变了或被删了」。
- **改进建议**：
  1. 对标 C# 游戏 mod 生态（如 `Microsoft.DotNet.ApiCompat`、ILSpy Assembly Diff），在不引入重型外部依赖的前提下，为 `diff --mod-root` 增加两项轻量化增强：
     - 扫描目标 mod 中的 `[HarmonyPatch(...)]` / `AccessTools.*` 目标类名与方法名，单独在报告顶部高亮「被 Patch 类型/方法命中变化」。
     - 对命中的少数变化 `.cs` 文件，用轻量签名提取（或可选调用 `dotnet` / Roslyn 静态分析小工具）输出「新增/删除/变更的公开与受保护成员签名摘要」，而不只是文件名列表。

### U-06：第一步「可运行副本」与收口「一式三份」部署缺少只读自检命令

- **级别**：中（减少重复手工检查与存档降级误判）
- **位置**：[SKILL.md](../9.SRC/mod-auto-update/SKILL.md#L46-L59)、[config.example.json](../9.SRC/mod-auto-update/config.example.json)
- **现象与原因**：
  1. 第一步把「参考快照」和「可运行副本」并列为初始环境准备，但 `autoupdate.py` 只有 `snapshot` 子命令，完全没有覆盖可运行副本和交付部署的只读核对。
  2. `config.json` 将正式游戏目录和 `STS2-Runtimes/` 副本目录混放在 `game_dirs` 数组中，工具无法自动区分哪一个是正式游戏目录、哪一些是独立运行副本。
  3. 每次执行第一步或收口部署，Agent 都要手写命令检查：目标版本副本是否存在且 `release_info.json` 匹配、当前是否有 `SlayTheSpire2.exe` 进程占用、目标副本版本是否低于正式游戏目录版本（从而决定是否需要触发云存档 schema 降级提示），以及收口时正式目录与双副本的「一式三份」文件哈希是否一致。
- **改进建议**：
  1. 在本地配置中新增可选字段 `runtime_root`（指向 `STS2-Runtimes`）和 `live_game_dir`（指向 Steam 正式游戏目录）。
  2. 新增只读命令 `autoupdate.py env check <版本...>`（或 `runtime check`）：一次输出目标版本快照状态、运行副本存在性与版本元数据、是否有正在运行的 `SlayTheSpire2.exe` 进程、目标版本是否低于正式游戏版本（自动标出云存档降级确认提醒），并在指定 `--mod-root` 时顺便校验「一式三份」已部署 mod 的逐文件 SHA-256 一致性。

### U-07：`github.py` 硬编码版本号且 `/releases/latest` 会跳过预发布版本；失败 `.staging/` 无清理提示

- **级别**：中（版本演进与 beta 适配场景下的代码细节隐患）
- **位置**：[github.py](../9.SRC/mod-auto-update/scripts/autoupdate_lib/github.py#L132)、[github.py](../9.SRC/mod-auto-update/scripts/autoupdate_lib/github.py#L200-L230)、[snapshots.py](../9.SRC/mod-auto-update/scripts/autoupdate_lib/snapshots.py#L596-L601)
- **现象与原因**：
  1. `github.py` 第 132 行将 `User-Agent` 写死为 `"AutoUpdate/0.4.0-dev"`，未引用 `autoupdate_lib.__version__`，后续升版时必然失配。
  2. `query_latest` 首先请求 `repos/{repo}/releases/latest`；GitHub 该接口默认**排除 prerelease 与 draft**。当基础 mod（例如 `STS2-RitsuLib` 或 `BaseLib`）为了适配 STS2 beta 版而发布 `v0.7.0-beta.1` 这类预发布 Release 时，工具仍会报告旧的正式版，可能误导 beta 适配。此外，`tags?per_page=100` 未翻页，标签超过 100 个时可能漏掉新标签。
  3. `snapshots.py` 在反编译失败后把 `.staging/v<版本>-<时间戳>-<pid>` 原地保留（每份反编译产出约 50 MB 以上），但 `snapshot check` 不会提醒存在残留 `.staging/` 目录。
- **改进建议**：
  1. `github.py` 的 `User-Agent` 改为 `f"AutoUpdate/{__version__}"`。
  2. `query_latest` 可在输出正式版的同时，可选检查最新一页 `releases?per_page=10` 中是否存在更新的 prerelease 并在报告「说明」中单独提示（不影响既有正式版状态语义），防止 beta 适配漏看预发布依赖。
  3. `snapshot check` 检测到 `snapshot_root/.staging/` 非空时，在「说明」区提示残留目录数量与占用体积，提醒用户按需清理。

### U-08：`10.OUTPUT/` 已堆积 11 个候选包，与 `AGENTS.md` 保留三版规则偏离；`TEST.md` 登记负担过重

- **级别**：中（仓库治理成本持续放大）
- **位置**：[OUTPUT.md](../10.OUTPUT/OUTPUT.md)、[TEST.md](../8.TEST/TEST.md)、[AGENTS.md](../AGENTS.md)
- **现象与原因**：
  1. `ModAutoUpdate/AGENTS.md` 规定 `10.OUTPUT`「仅保留最近三个版本的成品项目，变更历史由 Release 提供」，但当前目录实际保留了从初版到 r11 共 **11 个** `.zip` 文件，全部纳入 Git 跟踪。
  2. `8.TEST/TEST.md` 已膨胀至 259 行，包含 147 条日志记录和 60 余个 `work/test-*` 目录登记（这些 `work/` 目录全部标记为 `是否清理=否`、`引用和复用=否`），每次小迭代都会叠加 3 至 5 个新 `work/` 登记项，消耗大量上下文与人工维护成本。
- **改进建议**：
  1. 请用户确认 `0.4.0-dev-rN` 修订候选包是否也按「仅保留最近三个」处理；获批后将 `r9` 之前的旧候选包经回收站清理，降低仓库膨胀。
  2. 对自动化单元测试产生的临时夹具目录，建议改用系统临时目录（测试通过自动回收、仅失败时保留路径到日志），避免把上百个一次性测试夹具目录写进 `8.TEST/0.4.0-dev/work/` 和 `TEST.md`。

### U-09：父级 `Mod/AGENTS.md` 存档与 `Jmclib` 描述滞后，入口存在一处小格式瑕疵

- **级别**：低（跨文档一致性打磨）
- **位置**：[SKILL.md](../9.SRC/mod-auto-update/SKILL.md#L38)、父级 `Mod/AGENTS.md`
- **现象与原因**：
  1. 父级 `Mod/AGENTS.md` 仍写着「不用担心损坏存档」和 `Jmclib`，与 `STS2-Runtimes/README.md` 实测的云存档 schema 27 降级回写 schema 24 事实及 18 个活跃 mod 实际依赖不完全一致（此前 `009-R` 已指出，尚未获批修订）。
  2. `SKILL.md` 第 38 行写为 `（以115版本为例）`，缺少数字两侧空格且使用简称 `115`，与下一行 `0.115.0` 口径略有差异。
- **改进建议**：
  1. 经用户同意后，顺手同步更新父级 `Mod/AGENTS.md` 的旧版存档降级提示，并确认 `Jmclib` 是否仍需保留。
  2. 下次修订 `SKILL.md` 时将 `（以115版本为例）` 顺手改为 `（以 0.115.0 版本为例）`。

## 与外部同类项目及实践的对标启示

结合 Anthropic 官方 Agent Skills 规范、`Pathoschild.Stardew.ModBuildConfig`、`Microsoft.DotNet.ApiCompat` / ILSpy Assembly Diff 等同类实践，`ModAutoUpdate` 的既有优势与可借鉴方向如下：

| 对标维度 | 同类项目 / 业界实践 | `ModAutoUpdate` 现状 | 可直接借鉴的轻量化做法（贴合个人工作流） |
|---|---|---|---|
| **渐进式披露与脚本封装** | Anthropic Agent Skills 建议入口 `SKILL.md` 控制在 500 行内，将高频确定性步骤下沉为脚本，参考资料按需加载 | 已做得很好：入口 144 行、2 份 `references/`、3 支零第三方依赖 Python 脚本 | 把第一步运行副本自检、收口「一式三份」哈希比对和 `.csproj` 自动部署检测也下沉为轻量只读子命令，减少靠 prose 约束 |
| **技能评测（Evals）** | 强调正例触发、反例不触发、边界场景与行为结果回归，而不依赖脆弱文本断言 | 已有 2 条正例只读行为测试，但大量测试仍是中文短语子串断言，缺反例测试与完整修改闭环测试 | 补 1 至 2 条反例测试（例如「从零写新 mod」「只发布 GitHub Release」不应误触发 `mod-auto-update`）及 1 次真实 mod 维护闭环 |
| **C# Mod 构建与跨版本隔离** | SMAPI 的 `Pathoschild.Stardew.ModBuildConfig` 通过统一 MSBuild 属性开关控制自动部署与游戏路径 | 18 个本地 mod 的 `.csproj` 属性名不统一，2 个核心 mod 构建时默认写正式游戏 `mods/` | 在技能已知坑与只读预检中直接识别 `AfterTargets="Build"` 和实际属性名，防止验证污染正式目录 |
| **游戏更新 API 差异分析** | `.NET` 生态采用 `Microsoft.DotNet.ApiCompat` / ILSpy Assembly Diff 比较程序集符号破坏性变更 | 目前为全量文件 SHA-256 + 文件名标识符静态筛选，对 Harmony Patch 与方法签名变更粒度偏粗 | 为 `diff --mod-root` 补充 Harmony Patch 目标扫描与命中文件成员签名摘要，兼顾轻量与精准 |

## 建议的优先级路线图

不追求大而全，按「先消除泄露与事故风险 → 再补实测暴露的脚本缺口 → 最后做真实实战验证」的顺序推进：

1. **立刻修复（高价值、低成本）**：清理 `SKILL.md` 第 141、143 行的本机真实用户路径（U-01）；在 `gate.py` 补充 `9.SRC` / `10.OUTPUT/*.zip` 隐私扫描与 `release.py --version` 冒烟（U-01、U-04）；在 `SKILL.md` 与 `runtime-copy.md` 补充 `.csproj` 自动部署 `CopyModToGame` 警示（U-02）。
2. **下一小版本迭代（工具增强）**：升级 `deps check` 识别可变工坊直引漂移与清单 `version` 字段（U-03）；修复 `github.py` 的硬编码 `User-Agent` 与预发布提示（U-07）；增加只读 `env check` 覆盖运行副本、进程占用、云存档降级提醒与「一式三份」部署校验（U-06）。
3. **实战验证与治理（需用户拍板）**：在下次真实维护任务中跑通 1 次完整的第四步修改闭环并收集真实「技能反馈」（U-04）；由用户决定是否按三版规则经回收站清理 `10.OUTPUT/` 旧候选包与 `8.TEST/` 旧 `work/` 夹具（U-08），以及是否补做 `diff` 的 Harmony/成员签名摘要（U-05）。
