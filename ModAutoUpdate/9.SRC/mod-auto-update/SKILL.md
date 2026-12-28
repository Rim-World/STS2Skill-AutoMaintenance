---
name: mod-auto-update
description: 维护《杀戮尖塔 2》已有 mod 时使用。适用于游戏更新后把 mod 适配到指定版本、补齐或检查对应版本的参考快照、准备目标版本的可运行测试副本、比较两个游戏版本的源码与本地化及资源差异、检查基础 mod 依赖更新，以及改完后按项目规范自检、独立审阅、最终验证、整体深入审阅和文档收口，并向用户详细说明怎样在游戏里确认。当前初版内置参考快照、版本差异和依赖检查三个工具。
---

# 《杀戮尖塔 2》mod 自动维护

本技能用于维护已有的《杀戮尖塔 2》mod，聚焦游戏版本适配与基础 mod 依赖更新。用户至少给出目标游戏版本，也可以补充要修的 bug 或行为调整；未给出目标版本时先问清楚，不要猜；未指定 mod 时默认当前工作区。

本技能不负责从零制作 mod，也不负责 GitHub Release 或 Steam 创意工坊发布。目标仓库及其上级的 `AGENTS.md` 继续管通用施工规则；本技能补充 STS2 专属维护知识、内置事实工具与默认审阅收口流程。

## 开工前

1. 读目标仓库及其上级的 `AGENTS.md`；开工前查已有的需求与历史决策、设计与契约、计划、维护记录、上一版本测试与用户确认、历史变更和已知限制等历史资料，复用已有决策与资料，不重复调查已确认事实。
2. 找到目标 mod 的清单、工程文件、构建入口、测试入口和依赖声明。不同仓库的目录和入口可能不一样，不要直接套用另一个仓库的布局。
3. 确认目标版本（通常兼容正式版与最新 beta 共一至两个版本）、目标 mod、可选改动说明，以及**本次是否属于 beta 版本迭代**（按上级 `AGENTS.md`，beta 更新时必须同步停止兼容上一 beta 旧版本）。
4. 在本文件所在的技能目录运行命令。工具一般只使用 Python 标准库；反编译调用本机 ilspycmd，依赖查询优先本机 `gh`，`gh` 失败时自动回退匿名 GitHub REST 接口。

## 本地配置

工具按 `--config <路径>` → 环境变量 `MOD_AUTO_UPDATE_CONFIG` → `%USERPROFILE%\.mod-auto-update\config.json` 顺序加载 UTF-8 JSON 配置，字段见 [config.example.json](config.example.json)：

| 字段 | 内容 |
|---|---|
| `snapshot_root` | 参考快照根目录（必须已存在），下含 `v<版本>/`。 |
| `game_dirs` | 本机游戏目录数组（按优先级），根下须含 `release_info.json`、`SlayTheSpire2.pck`、`data_sts2_windows_x86_64\sts2.dll`。 |
| `ilspycmd` | 反编译工具绝对路径或命令名。 |
| `installed_mod_dirs` | 可选字符串数组，存放已安装 mod 的目录（直属子目录为一个安装包），用于检查本机基础 mod 版本。 |

路径变化时只改本地配置，不写进技能源码；缺失、失效或有歧义时先查当前工作区线索，仍不明确就询问用户。

## 第一步：准备目标版本的初始环境

初始环境包括**参考快照**与**可运行游戏副本**。两类资源都必须核对是否已有满足要求的可用项；已有直接复用，缺失再按各自规范准备。

### 1. 目标版本的参考快照（每次核对）

对每个目标版本先做只读检查（以115版本为例）：

```powershell
python scripts/autoupdate.py snapshot check 0.115.0
```

- `complete`（退出 0）：直接复用，不运行 `snapshot create`。
- `missing`（退出 4）：运行 `python scripts/autoupdate.py snapshot create 0.115.0`（必要时加 `--source-dir "<目录>"`）从同版本游戏文件生成。工具先写入 `.staging/` 并自检通过后才落位，不改动游戏目录与已有快照。
- `partial`（退出 4）：工具不覆盖已有目录；将缺项和目录告知用户，询问处理方式。

### 2. 目标版本的可运行副本（每次核对）

参考快照不能启动游戏。对每个目标版本都必须核对可运行副本，不论本次是否需要运行测试：已有经核实可用的同版本副本直接复用，即使尚未启动过也不得再建一份；没有现成可用副本时，**先阅读 [references/runtime-copy.md](references/runtime-copy.md)**，按细则从同版本完整游戏来源新建，不因本次只做静态比较、修改源码或编译构建而跳过。缺少核实为同版本的完整游戏来源时，如实报告阻塞并请用户提供或安装，不拿相邻版本顶替；不依赖该副本的静态工作可以继续。本次不运行测试时仍写明「跳过：本次不进行运行测试」；需要加载、探针、AutoSlayer 或实机前自动检查时，再按细则核对启动占用与旧版存档降级风险。

## 第二步：比较两个完整版本

比较两个 `complete` 快照的源码 `.cs`、本地化 JSON 键和 PCK 资源路径：

```powershell
# 面向目标 mod 筛选命中交集（推荐先运行，体积小；保留全量计数与静态筛选边界说明）
python scripts/autoupdate.py diff 0.114.0 0.115.0 --mod-root "<目标 mod 仓库>"

# 全量差异写入尚不存在的新文件（不覆盖已有文件、不得写入 snapshot_root）
python scripts/autoupdate.py diff 0.114.0 0.115.0 --output "<目标仓库 TMP 路径>/diff-0.114.0-to-0.115.0.txt"
```

`--mod-root` 仅基于静态文本、标识符和 `res://` 路径匹配，不能覆盖反射、动态拼接或基类间接影响；需排查隐蔽影响时查看全量差异。差异报告只提供事实，不代表 API 或兼容性结论，下一步必须阅读受影响的新旧反编译源码。

## 第三步：检查依赖

当前活跃 mod 实际使用的基础 mod 为 [`STS2-RitsuLib`](https://github.com/BAKAOLC/STS2-RitsuLib)（截至 2026-12-25 只读核查，18 个活跃 mod 中有 5 个引用它：达弗修改、回调头冠、角色 mod 屏蔽、优化棱彩宝石、Stats The Spire）。登记表中还包含 [`BaseLib`](https://github.com/Alchyr/BaseLib-StS2)（当时无活跃 mod 引用）。该名单非封闭名单，实际依赖与版本以目标仓库和工具结果为准，不得写死版本。

```powershell
python scripts/autoupdate.py deps check --root "<目标 mod 仓库>"
```

工具只读汇总清单 `min_version`、`.csproj` 的 `PackageReference` / `Reference`（含条件属性与 `Directory.Build.props` 提醒）、本机安装版本与 GitHub 上游版本（`gh` 不可用时自动回退匿名 HTTPS）。四种运行环境状态按原意处理：

| 状态 | 含义与动作 |
|---|---|
| `current` | 本机已知版本满足声明且不低于上游。**必须同时查看「工程引用对比」与「清单声明对比」**：即使本机工坊已自动更新，若 `.csproj` 包版本仍落后上游，须评估同步升级并核对目标游戏版本兼容。 |
| `update_available` | 上游高于本机最高版本。先向用户说明当前版本、可用版本与影响范围，核对兼容性后再更新声明、引用与代码并验证；最新版不适配目标游戏版本时可选兼容版本并说明取舍。 |
| `blocked` | 至少一个本机安装副本低于 `min_version`。向用户报告旧副本路径与版本，由用户确认替换或调整声明，不得静默忽略或擅自改游戏目录。 |
| `unknown` | 上游查询失败、未登记、缺少本机安装或版本无法解析。如实报告失败项，不得写成「已是最新」或已兼容。需补登记仓库时先核实再改 `scripts/autoupdate_lib/dependencies.json`。 |

## 第四步：修改、审阅、验证与收口

产生代码、配置、资源或交付相关修改时，**进入审阅与收口前先阅读 [references/review-and-report.md](references/review-and-report.md)**（内含历史资料核对与 P0–P3 定级校准、返工上限、用户裁剪口子、两份标准只读子代理审阅提示词模板与汇报检查表）。只读查询或只生成快照不进入本流程。

1. **修改施工**：结合差异事实读新旧源码改代码；同步处理依赖更新；若本次为 **beta 版本迭代**，按上级 `AGENTS.md` 同步停止兼容上一 beta 旧版本（清理失效的条件编译、`Compat` 引用、构建矩阵条目与过期版本说明）。
2. **快速自检**：服从目标仓库及上级 `AGENTS.md` 的构建与测试入口。只改注释、小幅文本、界面或小开关时使用项目认可的简单测试即可；如实记录实际检查项。
3. **独立子代理审阅 diff**：先查目标仓库的历史决策与资料，再使用全新上下文、严格只读的子代理审阅本次 diff 与直接影响（复用 `references/review-and-report.md` 模板 A），按 P0–P3 报告问题。
4. **复核并仅修复 P0、P1**：主 Agent 先查历史资料校准定级，再逐条复核；成立的 P0、P1 必须修复并重跑受影响自检；P2、P3 只登记不修。
5. **最终验证**：对最终候选覆盖适用目标版本并留存日志与产物。验证未通过或必需检查阻塞时不得进入整体审阅。
6. **整体深入审阅**：最终验证通过后，另派全新上下文的独立只读子代理，提供相关历史资料后审阅整仓并出具报告（模板 B）；保存原始报告或完整结论，不得删去不利结论。
7. **复核整体报告并处理**：仅修成立的 P0、P1，登记 P2、P3。若修改了源码、配置或产物，重跑最终验证并追加**最多 1 轮**独立定向复核；仍不通过则中止循环并向用户汇报。
8. **独立文档收口、部署与汇报**：代码与验证冻结后单独更新受影响的文档体系、索引与相对链接（只写证据支持的状态，用户未确认不得写「已验收」）；按上级 `AGENTS.md` 完成交付部署（验证阶段不碰正版目录，收口通过后按规则部署正版与双副本「一式三份」，目标仓库有特例时服从目标仓库）；最后按 `references/review-and-report.md` 检查表用中文详细汇报（必须写清两轮审阅每条问题与修复方案、未修 P2/P3 原因、文档提交推送情况，以及还有什么需要用户实机测试确认）。

用户明确调整或简化步骤时服从用户要求，并在文档与汇报中标明「跳过（用户指定）」。无法使用独立子代理时如实报告未审阅或阻塞，不得冒充独立审阅。

## 退出码速查

| 命令 | 0 | 2 | 3 | 4 | 1 |
|---|---|---|---|---|---|
| `snapshot check` | 快照完整 | 参数/配置错 | 不返回 3 | 缺失或部分 | 内部错误 |
| `snapshot create` | 生成成功或完整未改 | 参数/配置错 | 无同版来源、目录不完整等 | 提取/反编译/自检失败 | 内部错误 |
| `diff` | 比较完成无坏数据 | 参数/配置/`--mod-root`错 | 有快照非 `complete` | 本地化 JSON 或清单有解析错 | 内部错误 |
| `deps check` | 无解析错且仅 `current`/`update_available` | 参数/配置错 | 目标或清单不可用 | 有 `blocked`/`unknown` 或解析错 | 内部错误 |

## STS2 已知坑

- PCK 里的 `src/**/*.cs` 是空占位，源码必须看 `decompiled/`；0.115.0 起反编译前须将 `sts2.xml` 与 `sts2.dll` 放同目录，否则丢注释并产生约 1,800 个假差异。
- `min_game_version` 只表示最低版本；依赖同时出现在清单与 `.csproj`；`RitsuLibCompatTarget` 是游戏兼容目标，不是 RitsuLib 自身版本。
- 许多 `build.ps1` 写死本机路径与安装目录，直接调用不能证明多版本隔离构建。
- 文件哈希或静态筛选命中只提供定位线索，不等于公开 API 或语义兼容性结论。

## 命令速查

```powershell
python scripts/autoupdate.py snapshot check 0.115.0
python scripts/autoupdate.py snapshot create 0.115.0 --source-dir "C:/Game/Steam/steamapps/common/Slay the Spire 2"
python scripts/autoupdate.py diff 0.114.0 0.115.0 --mod-root "C:/Users/<user>/Desktop/Mod/STS2Mod-示例"
python scripts/autoupdate.py diff 0.114.0 0.115.0 --output "D:/path/to/new-report.txt"
python scripts/autoupdate.py deps check --root "C:/Users/<user>/Desktop/Mod/STS2Mod-示例"
```
