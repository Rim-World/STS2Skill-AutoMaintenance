# ModAutoRelease 迭代审阅与改进报告

| 项目 | 内容 |
|---|---|
| 类型 | R，项目审查与迭代改进报告 |
| 审阅时间 | 2027-01-02 00:45（北京时间） |
| 审阅对象 | `ModAutoRelease` `0.2.0-dev`（r3 候选基线，提交 `6375496`） |
| 审阅范围 | 全部 4 份历史用户 prompt、入口 [SKILL.md](../9.SRC/mod-auto-release/SKILL.md) 与 3 份参考文档、全部 Python 工具源码、同步安装脚本、双目录安装副本与 `10.OUTPUT`、核验记录 [001-T](001-T-发布技能调研与核验.md) 至 [004-T](004-T-本地仓库同步与技能背景修订核验.md)、真实试跑产物 `STS2Mod-角色mod屏蔽/README.md`、本机 18 个活跃 `STS2Mod-*` 仓库与 `mods/` 安装目录现状，以及外部同类技能与 mod 发布自动化实践 |
| 审阅方式 | 只读源码审阅、历史 prompt 与契约交叉核对、18 个本地活跃 mod 仓库及游戏 `mods/` 目录只读扫描、双安装目录哈希比对、外部参考调研；未修改业务代码、未运行 `unittest`、未执行真实 `description` 修改与 GitHub Release 写入、未在 DSH 界面实测 `/mod-auto-release` |

## 结论摘要

`ModAutoRelease` 从 `0.1.0-dev` 快速迭代至 `0.2.0-dev` r3，定位非常克制清晰：仅允许用户显式调用（`disable-model-invocation: true`、`user-invocable: true`）、用 20 字节数字护栏保护手写 `description/`、以 `description` 为唯一底稿生成中英文互链 README、以本机已安装副本为基准逐字节核对并修复 GitHub Release 压缩包，并在 r3 补上了已有本地仓库背景与正常 `git commit` / `git push` 同步规则。本机 `.dsh/skills/mod-auto-release` 与 `.agents/skills/mod-auto-release` 均与 `9.SRC/mod-auto-release` 的 12 个文件逐字节一致。

对照 18 个本地活跃 mod 的真实文件形态、r2/r3 试跑中暴露的痛点以及外部 mod 发布自动化实践，本次审阅识别出 **9 项问题与改进空间**（4 项高优先级、4 项中优先级、1 项低优先级）：最核心的风险包括 `description_guard.py` 面对本机 CRLF/LF 混排描述文件易触发无定位报错且允许覆写快照绕过、`package_check.py` 缺少与 Release tag 和 `9.SRC` 清单的版本交叉校验（以及对运行期文件/含本机路径 `.pdb` 的提醒）、本地仓库定位与发布包同名修复仍靠 Agent 手工拼命令，以及 `github_release.py` 缺少瞬态 `HTTP 502` 重试与非交互环境隔离。

- **已确认事实**：以下全部发现均基于本仓库源码行号、核验记录以及 18 个本地活跃 mod 仓库与 Steam `mods/` 目录的只读扫描结果核实。
- **未验证范围**：未执行 `release.py` 命令，未运行 66 项自动化测试，未执行真实的 `description/` 版本数字修改，未启动游戏，也未在 DSH 界面实际键入 `/mod-auto-release`。

## 问题与改进总览

| 编号 | 类别 | 优先级 | 标题 | 关键位置 |
|---|---|---|---|---|
| R-01 | 护栏隐患与体验 | 高 | `description_guard.py` 对 CRLF/LF 换行变化极度敏感且无差异定位；`snapshot` 重复调用会静默覆写基线 | `scripts/release_lib/description_guard.py:101-118,149,200` |
| R-02 | 发布包基准盲区 | 高 | `package_check.py` 未校验已安装版本与 tag / 源码清单一致，且未告警运行期文件、框架 DLL 或含路径 `.pdb` | `scripts/release_lib/package_check.py:17,45-64` |
| R-03 | 工具链缺口 | 高 | 缺少「定位本地仓库」与「一键修复并清理临时目录」子命令，且未明确「新建 GitHub Release」是否归本技能管 | `SKILL.md:14-29,98-110`、`references/发布包核对与修复.md:45-77` |
| R-04 | 网络与门禁健壮性 | 高 | `github_release.py` 无 `HTTP 502` 重试、未设 `GH_PROMPT_DISABLED=1`，且公共门禁未冒烟检查 `release.py` | `scripts/release_lib/github_release.py:15-26,40-98`、`ModAutoUpdate/8.TEST/CI-CD/gate.py:577` |
| R-05 | README 校验盲区 | 中 | `readme_check.py` 不兼容 UTF-8 BOM、漏检 H3+ 风险标题，且不检查坏链、隐私路径与旧 MIT 许可矛盾 | `scripts/release_lib/readme_check.py:15-31,129,160-169` |
| R-06 | 技能对称性与边界 | 中 | 缺少「技能使用反馈」机制，且与目标仓库 `AGENTS.md` 保存用户 prompt 的规则存在优先级张力 | `SKILL.md:33,38-44,112-121` |
| R-07 | 真实覆盖与验证缺口 | 中 | 18 个 mod 中有 7 个无法走标准 description 改版本，无版本号描述的流程口径略模糊；缺真实 description 修改与 DSH 实测 | `SKILL.md:50-65`、`references/description规则.md`、`3.DOCS/004-T:42` |
| R-08 | 同类项目对标增强 | 中 | 可引入轻量化「发布前交叉预检（Pre-flight）」，避免把过旧副本或框架 DLL 推上 Release | 对标 `tcli`、`release-please`、SMAPI / STS2 社区打包实践 |
| R-09 | 代码细节与产物治理 | 低 | `release.py` 未设 `sys.dont_write_bytecode = True` 会污染安装目录；`10.OUTPUT/` 保留 5 个候选包超三版规则 | `scripts/release.py:1-17`、`package_check.py:205`、`10.OUTPUT/OUTPUT.md` |

## 详细发现与改进建议

### R-01：`description_guard.py` 对 CRLF/LF 换行变化极度敏感且无差异定位；`snapshot` 重复调用会静默覆写基线

- **级别**：高（在真实本地仓库中几乎必然高频踩坑，且存在基线被意外覆写的护栏缺口）
- **位置**：[description_guard.py](../9.SRC/mod-auto-release/scripts/release_lib/description_guard.py#L101-L118) 与 [description_guard.py](../9.SRC/mod-auto-release/scripts/release_lib/description_guard.py#L149-L210)
- **现象与原因**：
  1. **CRLF/LF 混排现状**：本次只读扫描本机全部 17 个含 `description/` 的活跃 mod 仓库，发现 4 个仓库存在 CRLF 或中英文混排换行：`STS2Mod-Stats The Spire`（中英文均 CRLF）、`STS2Mod-回调飞拳`（中英文均 CRLF）、`STS2Mod-优化棱彩宝石`（中文 CRLF、英文 LF）、`STS2Mod-死割`（中文 CRLF、英文 LF），其余 13 个为 LF。
  2. **原始字节比对与盲报错**：`description_guard.py` 第 200 行直接按原始字节执行 `_without_digits(old_content) == _without_digits(new_content)`。在 Windows 上，许多 AI 文件编辑工具写回文件时会自动将 CRLF 规范化为 LF（或改写 UTF-8 BOM）。一旦发生换行变化，工具只会笼统报错「`description/<name> 出现非数字字节改动（只允许修改版本号数字）`」，既不说明是否仅为换行符/BOM 差异，也不指出首个差异行号，导致 Agent 难以快速定位和恢复。
  3. **基线可被静默覆写**：`snapshot()` 第 117 行直接覆盖同路径的 `%TEMP%/mod-auto-release/description-<digest>.json`。如果 Agent 误先改文件再跑 `snapshot`，或在 `check` 失败后重跑 `snapshot`，护栏基线会被洗成已改动状态，随后 `check` 误判「0 字节改动、通过」。
- **改进建议**：
  1. 增强 `description check` 失败诊断：当 `skeleton_same` 为 `False` 时，自动检测「规范化 `\r\n`→`\n` 及去 BOM 后是否完全一致」——若一致则明确提示「仅发生换行符（CRLF↔LF）或 BOM 变更，请还原原始换行格式」；否则输出首个非数字差异所在的行号与简短上下文。
  2. 强化 `description snapshot` 保护：在生成快照时，如目标仓库为 Git 仓库且 `description/` 相对 `HEAD` 已有未提交改动，输出醒目警告并同时记录 `git HEAD` 的文件哈希供 `check` 交叉核对；当默认快照文件已存在且时间戳较近时，要求显式 `--overwrite` 才覆盖，避免误洗基线。
  3. 可在 `references/description规则.md` 提醒 Agent 编辑 CRLF 文件时保持原始换行符，或提供一个只替换指定行数字且原样保留字节换行的辅助子命令。

### R-02：`package_check.py` 未校验已安装版本与 tag / 源码清单一致，且未告警运行期文件、框架 DLL 或含路径 `.pdb`

- **级别**：高（在自动 `--clobber` 替换资产开启后，基准本身出错会直接把错版或脏文件推到公网 Release）
- **位置**：[package_check.py](../9.SRC/mod-auto-release/scripts/release_lib/package_check.py#L17) 与 [package_check.py](../9.SRC/mod-auto-release/scripts/release_lib/package_check.py#L45-L64)
- **现象与原因**：
  1. **基准版本失配风险**：`001-T` 第 3 节已指出「如果安装副本本身不是想发布的版本，核对通过也不能证明发布内容正确」。自 r1 起技能启用了显式调用下的自动 `--clobber` 同名资产替换，但 `release check` 与 `release package` 从不读取已安装目录清单里的 `version`，也不与目标 GitHub Release 的 `tag`（去掉前缀 `v`）或 `--mod-root` 下 `9.SRC` 的清单 `version` 对比。如果本机 `mods/` 里留的是旧版（或忘了构建新版），自动修复反而可能把 GitHub 上较新的 Release 覆盖成旧版二进制。
  2. **运行期生成文件与 `.pdb` 隐私隐患**：本次扫描 Steam 游戏 `mods/` 下全部 18 个 mod 安装目录发现：
     - `sts2_statsthespire_local` 含有 `settings.cfg`、`README_EN.md`、`README_ZH.md`、`LICENSE` 等额外文件；若后续其他 mod 在自身安装目录内产生运行期日志（`*.log`）、缓存或用户本地配置，仅排除 `.sts2-workshop-uploader/` 的 `collect_runtime_files` 会把这些脏文件一并打进 Release 包。
     - 18 个已安装 mod 中有 **13 个** 目录包含 `.pdb` 调试符号文件。`STS2Mod-Stats The Spire/9.SRC/sts2_statsthespire_local.csproj` 已专门开启 `<Deterministic>true</Deterministic>`、`<PathMap>` 和 Release 禁用 `.pdb`，防止二进制嵌入构建者的本机用户路径；而未配置 `PathMap` 的旧 mod `.pdb` 往往携带真实本机路径，打入公开 Release 存在隐私泄露风险。
  3. **未拦截误打包的框架/游戏程序集**：STS2 社区（`STS2-RitsuLib`、`BaseLib-StS2`）反复强调，普通 mod 压缩包不得夹带 `sts2.dll`、`0Harmony.dll`、`GodotSharp.dll` 或 `STS2-RitsuLib*.dll` / `BaseLib.dll`，否则会导致同 ID 双份加载崩溃；目前 `package_check.py` 对这类文件无任何预警。
- **改进建议**：
  1. 在 `release check` 和 `release package` 中读取已安装 mod 清单的 `version`：在线核对或提供 `--mod-root` 时，自动比对「已安装清单版本 vs Release tag vs `9.SRC` 清单版本」，不一致时直接阻断自动替换并清晰报错，防止用旧安装副本覆写新 Release。
  2. 在 `package_check.py` 中增加高风险内容告警（或可配置阻断）：检测到游戏/框架程序集（`sts2.dll`、`0Harmony.dll`、`STS2-RitsuLib*.dll`、`BaseLib.dll`）、运行期日志/临时后缀（`.log`、`.tmp`、`.bak`）或 `.pdb` 文件时，在检查结果中显式提示由用户确认。

### R-03：缺少「定位本地仓库」与「一键修复并清理临时目录」子命令，且未明确「新建 GitHub Release」是否归本技能管

- **级别**：高（直接对应 `003-T` / `004-T` 真实翻车现场与多步手工命令风险）
- **位置**：[SKILL.md](../9.SRC/mod-auto-release/SKILL.md#L14-L29)、[SKILL.md](../9.SRC/mod-auto-release/SKILL.md#L98-L110)、[发布包核对与发布.md](../9.SRC/mod-auto-release/references/发布包核对与发布.md)（审阅当时文件名不同）；对照父级 `Mod/AGENTS.md` 第 70 行
- **现象与原因**：
  1. **定位本地仓库仍靠纯文字规则**：`003-T` 之所以绕过已有本地仓库 `STS2Mod-角色mod屏蔽`，本质上是本地中文目录名与 GitHub 英文仓库名不同（本次扫描 18 个仓库全部都是中文目录名对应英文远端仓库名）。r3 虽然在 `SKILL.md` 写了「按 `git remote -v` 的 `origin` 地址定位」，但没有提供一键定位脚本，每次仍靠 Agent 手写循环遍历 `Desktop/Mod/` 并匹配已安装的 `mods/<ModFolder>`。
  2. **修复发布包需手拼 4 步且泄漏临时目录**：`references/发布包核对与修复.md` 要求 Agent 手工拼接 4 段命令（创建 `$env:TEMP\mod-release-repair-<guid>`、`release package`、`release check --zip-file`、`gh release upload --clobber`、再次在线 `release check`），而且文档**从未清理 `$repairDir`**，每次修复都会在 `%TEMP%` 遗留 MB 级 zip 文件。`002-T` 第 5 节也曾建议封装专用修复命令，至今未落地。
  3. **新建 Release 生命周期空白**：父级 `Mod/AGENTS.md` 规定「github 上 release 的发布由 agent 完成，用户负责 steam 创意工坊的上传与发布」。但当前 `ModAutoRelease` 只覆盖「核对并修复已有 Release」，如果一个刚维护完的新版本尚未创建 GitHub Release（tag 还没有对应 Release），`find_release` 会直接报错退出，技能正文也没说明此时应由本技能创建 Release 还是由用户先建。
- **改进建议**：
  1. 新增只读定位命令 `release.py repo locate --repo <owner/name|URL>`（或 `--mod-root`）：扫描 `%USERPROFILE%\Desktop\Mod\STS2Mod-*` 匹配 `origin` 地址，一次输出本地仓库路径、当前分支、工作区是否干净、相对 `origin` 的领先/落后提交数，以及通过 manifest `id` 匹配到的游戏 `mods/<ModFolder>` 路径。
  2. 新增封装命令 `release.py release repair --mod-root ... --installed-mod ... [--tag ...] [--asset ...]`：内部使用 `tempfile.TemporaryDirectory` 生成同名修复包 → 离线复核 → 校验版本一致（见 R-02）→ 执行 `gh release upload --clobber` → 在线复核 → 自动清理临时目录，大幅降低 Agent 误拼参数（如误传 `--tag` 或改错资产名）的风险。
  3. 请用户明确边界：当目标新版本尚未创建 GitHub Release 时，是否希望 `ModAutoRelease` 支持创建新 Release（上传经核对的 mod 压缩包与可选更新说明），或明确写进非目标由维护阶段/人工先建。

### R-04：`github_release.py` 无 `HTTP 502` 重试、未设 `GH_PROMPT_DISABLED=1`，且公共门禁未冒烟检查 `release.py`

- **级别**：高（已在真实测试中导致连续失败，且两技能工具健壮性不一致）
- **位置**：[github_release.py](../9.SRC/mod-auto-release/scripts/release_lib/github_release.py#L15-L26)、[github_release.py](../9.SRC/mod-auto-release/scripts/release_lib/github_release.py#L40-L125)、[gate.py](../../ModAutoUpdate/8.TEST/CI-CD/gate.py#L577-L610)
- **现象与原因**：
  1. `_run_gh` 调用 `gh` 时没有像 `ModAutoUpdate/github.py` 那样设置 `GH_PROMPT_DISABLED=1` 和 `NO_COLOR=1`，在认证异常或特殊终端环境下可能触发交互挂起或带 ANSI 颜色码的报错文本。
  2. `find_release` 与 `download_asset` 没有任何重试机制。在 `002-T` 中，对 `RevertSynchronize v1.2.2` 的在线核对连续两次因 GitHub 瞬态 `HTTP 502` 失败，导致当轮在线读回未验证。
  3. `select_runtime_asset` 仅排除名称含 `"source"` 或 `"源码"` 的 zip，若某仓库源码包命名为 `*-src.zip` 会被误当成候选运行包导致多候选报错；`infer_repo_from_git` 不支持 `ssh://git@github.com/owner/repo.git` 格式。
  4. 本仓库统一门禁 `ModAutoUpdate/8.TEST/CI-CD/gate.py` 的 `check_cli_smoke` 只跑 `autoupdate.py --version`，不跑 `release.py --version`，若 `release.py` 出现顶层导入错误无法被门禁冒烟拦截。
- **改进建议**：
  1. 在 `_run_gh` 中补齐 `GH_PROMPT_DISABLED=1` 与 `NO_COLOR=1`。
  2. 为只读的 `find_release` 和 `download_asset` 增加 2 至 3 次有限退避重试（仅针对 502/503/504 或连接重置等瞬态错误），并打印重试日志。
  3. `select_runtime_asset` 补充排除 `-src.zip` / `_src.zip`；`infer_repo_from_git` 兼容 `ssh://git@github.com/` URL。
  4. 在统一门禁 `gate.py` 中加入 `release.py --version` 冒烟检查。

### R-05：`readme_check.py` 不兼容 UTF-8 BOM、漏检 H3+ 风险标题，且不检查坏链、隐私路径与旧 MIT 许可矛盾

- **级别**：中（README 直接推送到公开 GitHub，静态护栏仍有明显可补齐空间）
- **位置**：[readme_check.py](../9.SRC/mod-auto-release/scripts/release_lib/readme_check.py#L15-L31)、[readme_check.py](../9.SRC/mod-auto-release/scripts/release_lib/readme_check.py#L129)、[readme_check.py](../9.SRC/mod-auto-release/scripts/release_lib/readme_check.py#L160-L169)
- **现象与原因**：
  1. 第 129 行使用 `encoding="utf-8"` 而非 `"utf-8-sig"`；若目标 README 带 UTF-8 BOM，首行 `# 标题` 会变成 `\ufeff# 标题`，无法被 `HEADING_RE` 识别。
  2. 第 160 行仅对 `h2_titles`（二级标题）匹配 `RISKY_HEADING_WORDS`。如果 Agent 把「更新日志」「测试声明」「免责声明」「已知限制」写成三级标题（`###`），`readme check` 不会产生任何警告。
  3. 本次只读扫描 18 个活跃 mod 仓库发现，**5 个仓库**（`STS2Mod-Stats The Spire` 英文、`STS2Mod-优化棱彩宝石` 中英文、`STS2Mod-至亮之焰` 中英文、`STS2Mod-角色mod屏蔽` 中英文、`STS2Mod-达弗修改` 中英文）的 `description/` 中仍写着「以 MIT 协议开源」或 `MIT License`，而仓库根目录 `LICENSE` 实际全部为 `MIT + NO CLAUDE License (MITNC-1.0)`。当 Agent 以 `description/` 为底稿重写 README 时，很容易把旧 `MIT` 句子原样带进正文，与文末 `## 许可证` 的 MITNC 1.0 自相矛盾。
  4. `readme check` 尚未检查 README 内的相对链接（例如 `[LICENSE](LICENSE)` 或图片链接 `pics/...`）是否真实存在，也未扫描是否误写入本机真实用户目录路径。
- **改进建议**：
  1. 将文件读取编码改为 `utf-8-sig`。
  2. 将 `RISKY_HEADING_WORDS` 的检查范围扩大到全部非固定标题（H2 至 H6）。
  3. 增加三项低成本静态检查：README 相对路径链接存在性检查；本机真实用户目录路径隐私检查（复用 `gate.py` 的占位词白名单）；正文出现非 MITNC 的「MIT 协议 / MIT License」字样时发出警告，提示核对 `description` 并在最终汇报中记录为「description 发现但未修改的问题」。

### R-06：缺少「技能使用反馈」机制，且与目标仓库 `AGENTS.md` 保存用户 prompt 的规则存在优先级张力

- **级别**：中（两技能体验不对称，且跨仓库规则存在隐性冲突）
- **位置**：[SKILL.md](../9.SRC/mod-auto-release/SKILL.md#L33)、[SKILL.md](../9.SRC/mod-auto-release/SKILL.md#L38-L44)、[SKILL.md](../9.SRC/mod-auto-release/SKILL.md#L112-L121)
- **现象与原因**：
  1. 用户在 `ModAutoUpdate` 迭代中（prompt 0027）明确要求技能具备「使用反馈」机制，让 Agent 在每次使用后单列「技能反馈」汇报脚本错漏、流程缺陷或改进机会。但 `ModAutoRelease` 的「最终汇报」7 条清单中完全缺少这一项；实际上 `ModAutoRelease` 刚在首次试跑就暴露了本地仓库定位与 DSH 调用说明两项流程问题，更需要持续回收使用反馈。
  2. 规则优先级张力：`SKILL.md` 第 33 行要求先读目标仓库的 `AGENTS.md`，但第 38–44 行又规定「本技能在本地只可修改两类文件（`description/` 数字与根目录双语 README），除此之外不得修改其他文件」。然而本机所有 `STS2Mod-*` 仓库的 `AGENTS.md` 均要求「每轮对话必须在 `1.PRD/用户prompt` 保存用户本轮 prompt」。当用户在某 mod 仓库内执行 `/mod-auto-release` 时，这两条规则直接打架（写 `用户prompt` 违反技能两类文件白名单，不写则违反目标仓库 `AGENTS.md`）。
- **改进建议**：
  1. 在 `ModAutoRelease` 的 `SKILL.md` 中新增轻量「使用反馈」要求，并在最终汇报补上第 8 项「技能反馈」（无发现写「无」，不擅自修改技能，不为找反馈额外审查技能），与 `ModAutoUpdate` 保持一致。
  2. 在 `SKILL.md` 明确写清规则优先级：说明在执行 `/mod-auto-release` 时，仅允许写入的已跟踪文件为 `description/` 版本数字和双语 README；对于目标仓库 `.gitignore` 排除的 `1.PRD/用户prompt/`，明确规定是「免于写入」还是「允许额外保存但不纳入 git 提交」，消除执行歧义。

### R-07：18 个 mod 中有 7 个无法走标准 description 改版本，无版本号描述的流程口径略模糊；缺真实 description 修改与 DSH 实测

- **级别**：中（覆盖 18 个真实仓库时的流程边界与验证缺口）
- **位置**：[SKILL.md](../9.SRC/mod-auto-release/SKILL.md#L50-L65)、[description规则.md](../9.SRC/mod-auto-release/references/description规则.md)、[002-T](002-T-发布规则修订核验.md#L25)、[004-T](004-T-本地仓库同步与技能背景修订核验.md#L42)
- **现象与原因**：
  1. 按本地 18 个活跃 mod 实测：`STS2Mod-修改奥斯提受击判定` 无 `description/` 目录；`回收`、`幻杀`、`死割`、`潦草急就`、`计算下注`、`进化` 6 个仓库的 `description/` 文件中没有写任何游戏版本号。合计 7/18 个仓库无法按标准流程执行「修改 description 适配版本号」。
  2. 对于「有 `description/` 但其中没有游戏版本号」的 6 个仓库，当前 `SKILL.md` 第 56 行写着「如果必要修改会超过 20 字节或需要改数字以外的内容，不要修改，直接向用户报告」，没有明确说明此时是**中止整条发布流程**，还是**记为『description 无版本号、未修改』并继续执行第二步 README 和第三步发布包核对**。
  3. 截至 r3，仍存在三项明确未验证范围：① 从未在真实仓库执行过一次 `description` 版本数字修改（试跑跳过了第一步）；② 从未在 DSH 界面实际键入 `/mod-auto-release` 验证命令面板发现与触发；③ 从未对 `ModAutoRelease` 执行过独立审阅。
- **改进建议**：
  1. 在 `SKILL.md` 和 `references/description规则.md` 明确无版本号描述的处理口径：完整发布流程遇到 `description/` 不含游戏版本号时，不改写 description，记录「未修改（description 不含游戏版本号，如需写明请用户手动补充）」，继续执行第二步 README 与第三步发布包核对。
  2. 在 DSH 界面实际输入 `/mod-auto-release` 实测一次触发，并在一个真实仓库（最好是含 CRLF 的仓库，例如 `STS2Mod-优化棱彩宝石`）实测一次完整三步流程（含 `description` 版本数字更新）。

### R-08：对标同类 mod 发布自动化实践，可引入轻量化「发布前交叉预检（Pre-flight）」

- **级别**：中（从「单一基准核对」升级为「全链路一致发布护栏」）
- **位置**：对标 Thunderstore `tcli`、SMAPI `ModBuildConfig`、`release-please` 与 STS2 社区 Release 打包规范
- **现象与原因**：
  1. 同类游戏 mod 发布工具（如 Thunderstore CLI `tcli`、SMAPI 打包脚本、GitHub Actions mod 发布流水线）通常在上传前强制执行「多源元数据交叉校验」，防止以下典型发布事故：
     - Git Release tag 版本 ≠ manifest `version` ≠ `.csproj <Version>` ≠ 压缩包文件名中的版本号；
     - 误将宿主/框架 DLL 或开发期残留文件打进玩家压缩包；
     - README 里写的最低依赖版本（如 RitsuLib `min_version`）落后于 `9.SRC` 清单。
  2. `ModAutoRelease` 当前的优势在于「以已安装并测试的本机副本为字节级真源」，这非常契合个人工作流；在此基础上，只需补少量只读交叉校验，就能在不增加复杂配置的前提下挡住「已安装副本过旧」「tag 与 manifest 错位」「误打包框架 DLL」三类高发人为失误。
- **改进建议**：
  1. 为 `release.py` 增加只读校验逻辑（可并入 `release check` 或作为 `release preflight`）：核对「本地 git 仓库 `origin` 同步状态 + `9.SRC` 清单 version + 已安装副本清单 version + GitHub Release tag + 压缩包是否误含框架 DLL + README 中许可证与链接」。
  2. 保持个人工作流的克制原则：不引入云端 GitHub Actions、不引入多平台模板配置，全部以本机零第三方依赖 Python 脚本执行。

### R-09：`release.py` 未禁止写入字节码会污染安装目录；`10.OUTPUT/` 保留 5 个候选包超三版规则；一处死回退代码

- **级别**：低（工程卫生与产物治理）
- **位置**：[release.py](../9.SRC/mod-auto-release/scripts/release.py#L1-L17)、[package_check.py](../9.SRC/mod-auto-release/scripts/release_lib/package_check.py#L205)、[OUTPUT.md](../10.OUTPUT/OUTPUT.md)
- **现象与原因**：
  1. `ModAutoUpdate` 的入口脚本 `autoupdate.py` 第 8 行设置了 `sys.dont_write_bytecode = True`，而 `ModAutoRelease` 的入口脚本 `release.py` 没有设置这一行。用户或 Agent 按 `SKILL.md` 文档直接执行 `python scripts/release.py ...`（不带 `-B`）时，Python 会在 `%USERPROFILE%\.dsh\skills\mod-auto-release\scripts\release_lib\__pycache__\` 下持续写入 `.pyc` 缓存文件。此外，`release.py` 第 13 行保留了不再使用的 `# noqa: E402` 注释（项目已统一改用 Pylint）。
  2. `package_check.py` 第 205 行 `result.expected_top = result.expected_top or zip_path.stem` 属于不可达回退逻辑，因为 `check_zip_data` 已经保证 `expected_top` 为非空 `installed_mod.name`。
  3. `ModAutoRelease/10.OUTPUT/` 当前保留了 5 个历史候选包（`0.1.0-dev` r1/r2 与 `0.2.0-dev` r1/r2/r3），超出 `AGENTS.md`「仅保留最近三个版本的成品项目」的约定。
- **改进建议**：
  1. 在 `release.py` 导入 `release_lib` 前补上 `sys.dont_write_bytecode = True`，顺手清理无效的 `# noqa: E402` 和 `package_check.py` 第 205 行死回退。
  2. 向用户确认后，按三版保留规则将 `0.1.0-dev-r1.zip` 与 `0.1.0-dev-r2.zip` 移入回收站。

## 与外部同类项目及实践的对标启示

| 对标维度 | 同类项目 / 业界实践 | `ModAutoRelease` 现状 | 可直接借鉴的轻量化做法（贴合个人工作流） |
|---|---|---|---|
| **高风险技能手动门控** | Anthropic Agent Skills 规范推荐用 `disable-model-invocation: true` 保护发布/部署类技能，通过 `/skill-name` 手动调用 | 已正确配置 `disable-model-invocation: true` 与 `user-invocable: true` | 尽快在真实 DSH 会话输入 `/mod-auto-release` 做一次端到端触发核验，补齐最后一块实测拼图 |
| **护栏脚本取代口头约束** | 将易出错步骤（路径定位、临时目录、原子替换、校验清理）收口进单一确定性脚本，减少 LLM 多步拼接漂移 | description 护栏与 README 检查已脚本化，但本地仓库定位与发布包修复仍靠 prose 指引手工执行 | 新增 `repo locate` 与 `release repair` 子命令，自动完成临时目录清理和版本交叉核对 |
| **发布产物交叉校验** | Thunderstore `tcli` / SMAPI 打包流程强制核对 tag、manifest、依赖框架排除与包布局 | 已做到本机副本逐字节校验，但未核对「副本版本 vs tag vs `9.SRC` 清单」及框架 DLL 排除 | 在 `release check` 与 `release repair` 加入版本一致性校验与框架 DLL / `.pdb` 告警 |
| **跨技能统一演进** | Monorepo 内多技能共享门禁冒烟、字节码防污染与反馈闭环机制 | 门禁未冒烟 `release.py`，缺少「技能使用反馈」节，且 `release.py` 漏设 `dont_write_bytecode` | 对齐 `ModAutoUpdate` 的反馈节、门禁冒烟与 `dont_write_bytecode` 习惯，形成统一体验 |

## 建议的优先级路线图

按「先消除真实使用高发坑与自动覆盖风险 → 再补齐一键脚本 → 最后做完整真机试跑」推进：

1. **立刻修复（防翻车与防误覆盖）**：改进 `description_guard.py` 的 CRLF/LF 诊断与防误覆写基线保护（R-01）；在 `package_check.py` 补充「已安装版本 vs Release tag vs `9.SRC` 清单」交叉校验及框架 DLL / `.pdb` 告警（R-02）；在 `github_release.py` 补 `GH_PROMPT_DISABLED=1` 与 `HTTP 502` 重试，并把 `release.py --version` 加入统一门禁（R-04）。
2. **下一小版本迭代（提效与护栏增强）**：新增 `repo locate` 和 `release repair`（含自动清理临时目录）（R-03）；增强 `readme_check.py` 支持 `utf-8-sig`、H3+ 风险标题、相对链接、隐私路径与旧 MIT 许可告警（R-05）；补齐「技能使用反馈」、明确无版本号 description 及目标仓库 `AGENTS.md` 边界（R-06、R-07）；补 `sys.dont_write_bytecode = True`（R-09）。
3. **实战核验与治理（需用户确认）**：由用户决定是否让 `ModAutoRelease` 覆盖「新建 GitHub Release」（R-03）以及是否经回收站清理 `10.OUTPUT/` 旧包（R-09）；在 DSH 中实际输入 `/mod-auto-release`，选一个含 CRLF `description/` 的真实 mod（如 `STS2Mod-优化棱彩宝石`）跑通完整三步流程（R-07）。
