# 现有 mod 与参考资料库调研

> 2026-12-24 勘误：参考库现已整理为 `STS2-Reference/01-References/STS2/v<版本>/`。本文第二节记录的是调研时的旧编号目录状态。第一版工具读取现有版本桶，位置由本地配置给出，不按本文旧路径写入。

| 项目 | 内容 |
|---|---|
| 类型 | T，任务调研与经验 |
| 调研时间 | 2026-12-22 02:32 至 02:43 |
| 调研方式 | 只读检查目录、清单、csproj、脚本、参考库 README 与公开 GitHub 元数据 |
| 覆盖范围 | `Mod` 根目录下的 18 个活跃 `STS2Mod-*` 仓库；`STS2-Reference`；本机已安装游戏与 RitsuLib |

## 一、活跃 mod 的共同点与差异

### 清单文件名不统一

18 个活跃 mod 的 `9.SRC` 中，清单分为三种写法：

| 清单写法 | 数量 | 示例 |
|---|---:|---|
| 与程序集同名的 `.json` | 15 | `RecycleReplacementMod.json`、`DarvRelicPoolMod.json` |
| `mod_manifest.json` | 2 | 角色模组隔离、棱彩宝石过滤 |
| `manifest.json` | 1 | Stats the Spire |

清单都包含 `id`、`version`、`min_game_version` 等字段，但文件名和字段完整度不同。`min_game_version` 只表示最低版本，不能单独表达一个 mod 当前实际支持的全部版本；多版本支持信息还分散在 csproj 属性、注释和文档中。

### 依赖声明集中在少数 mod

当前 18 个清单中，5 个声明了 `STS2-RitsuLib` 最低版本：

| mod | 清单最低版本 |
|---|---:|
| 达弗修改 | 0.6.19 |
| 回调头冠 | 0.5.15 |
| 角色 mod 屏蔽 | 0.6.23 |
| 优化棱彩宝石 | 0.6.16 |
| Stats the Spire | 0.6.21 |

其余 13 个清单没有声明依赖。当前没有清单声明 `BaseLib`，但上级 AGENTS 已把 BaseLib 列为可能的依赖，因此依赖注册表仍需要覆盖它。

csproj 中的写法也不止一种：

- NuGet 包引用：`STS2.RitsuLib`、`STS2.RitsuLib.Compat.0.111.0`。
- 直接引用本机工坊文件：`Reference` 的 `HintPath` 指向 `compat/<版本>/STS2-RitsuLib.dll` 和 `shared/`。
- 不同 mod 编译时使用的兼容目标不同，例如 `0.111.0`、`0.114.0`。

因此，只读清单会漏掉编译引用，只读 csproj 会漏掉运行时最低版本。

### 构建入口与脚本

- 15 个活跃 mod 在 `9.SRC` 下有 `build.ps1`。
- 3 个没有 `build.ps1`：角色 mod 屏蔽、优化棱彩宝石、Stats the Spire，主要由 csproj/MSBuild 目标完成构建和复制。
- 常见流程是 `dotnet build`、Godot 无头导入与 `--export-pack`、复制 DLL、PCK、清单到游戏 `mods/`。
- 多个 `build.ps1` 直接写死游戏路径、Godot 路径和目标安装目录，适合个人环境，但不适合隔离的多版本矩阵。
- 个别 mod 会在构建时处理资源导入、额外 DLL、RitsuLib 变体或锁文件；通用构建器不能假定所有工程都能用同一组参数。

### 文档体系

- 大部分仓库有完整或部分编号文档体系，但编号并不统一，例如有的用 `1.ADR` 与 `5.ChangeLog`，有的用 `4.ADR` 与 `7.ChangeLog`。
- 活跃 mod 的文档模式不完全相同，不存在可以直接套用的单一目录表。
- AutoUpdate 必须从目标仓库读取实际文件和 `AGENTS.md`，不能把本文的观察写死成所有 mod 的规范。

## 二、参考资料库现状

### 目录与版本

`STS2-Reference` 当前顶层把版本目录和类型目录混排：

- `0.STS1-Reference`：塔 1 参考。
- `1.STS2-107Reference`：0.107.1。
- `2.STS2-111Reference`：0.111.0。
- `3.STS2-113Reference`：0.113.0，已标记弃用。
- `4.STS2-113.1Reference`：0.113.1。
- `5.STS2-114Reference`：0.114.0。
- `6.STS2-115Reference`：0.115.0。
- `7.STS2-Decompiled` 到 `12.Tools`：按内容类型归档。

这个结构已经占用了 `7` 到 `12`。若继续用「下一个编号加 STS2-版本-Reference」的命名方式，会和类型目录冲突，因此新快照需要独立目录。

### 完整度不一致

- 旧版本 `0.107.1`、`0.111.0` 只有反编译源码与本地化，没有留存对应程序集。
- `0.113.1`、`0.114.0`、`0.115.0` 留存了 `sts2.dll`；`0.115.0` 还留存了 `sts2.xml`。
- 参考库 README 记录：从 `0.115.0` 起，反编译时必须让 `sts2.xml` 与 `sts2.dll` 同目录，否则大量注释丢失，会制造约 1,800 个假差异。
- `3.STS2-113Reference` 已被标记为弃用，但仍留在目录中。

因此，「目录存在」不能等同于「版本资料完整」。检查工具必须核对快照清单和关键文件。

### 解包与反编译方式

- 已有 `extract-sts2-card-reference.py` 直接解析 PCK 头，提取 `localization/`、`filelist.txt` 与 `card-index-eng-zhs.json`；PCK 内的 `src/**/*.cs` 是空占位，不能当作源码。
- 反编译使用 `ilspycmd -p -r <游戏数据目录> -o decompiled assemblies/sts2.dll`，并保留程序集与 XML 文档。
- 解包脚本在多个旧版本目录各有一份，逻辑重复；适合收进统一工具。

## 三、本机环境快照

查询时点：2026-12-22 02:42。

| 项 | 观察值 |
|---|---|
| 已安装游戏分支 | Steam `public-beta` |
| 已安装游戏版本 | `v0.115.0`，commit `5b7e59a8` |
| Python | 3.14.7 |
| .NET SDK | 9.0.321 |
| ilspycmd | 9.1.0.7988 |
| Godot | 4.5.1.stable.mono |
| 已安装 RitsuLib | 工坊目录中的清单版本 0.6.24 |
| RitsuLib GitHub 最新 Release | `v0.6.24` |
| 参考库中 BaseLib 本地源码 | `BaseLib-v3.4.8`，清单版本 `v3.4.8` |
| BaseLib GitHub 最新 Release | `v3.4.10` |

版本号会随上游更新。本表只记录调研时的观察，不作为写死的期望值。

## 四、可复用的现有脚本类型

活跃 mod 中已经出现多类可通用化脚本：

| 类型 | 现有例子 | 共同价值 |
|---|---|---|
| 构建与部署 | 15 份 `build.ps1` | 重复的 dotnet、Godot、复制流程 |
| 版本校验 | `check-ritsu-version.ps1`、`verify-version.ps1`、`check-built-version.ps1` | 核对清单、程序集、产物版本 |
| PCK 检查 | `pck_list.py`、`pck-tool.py`、`list-pck.py` | 查看或提取 PCK 条目 |
| 本地化处理 | 各 mod 的 `extract-*-localization.py`、`check-localization-keys.py` | 从参考版本取文案、查缺失键 |
| 测试与探针 | 各版本的 `run_*.py`、`verify_*.py` | 运行游戏验证特定功能 |
| 文档与发布 | `check-user-prompt.py`、`package-release-zip.py` | 偏文档维护或发布，部分属于 AutoRelease |

其中构建、版本校验、PCK 检查、参考库生成与依赖检查最适合进入 AutoUpdate 的首版工具包。游戏内探针高度依赖具体 mod 的功能，不适合作为第一版通用工具。

## 五、对初版方案的约束

1. 项目发现必须覆盖三种清单写法和多种 csproj 引用方式。
2. 参考库需要新的可扩展快照目录和机器可读清单，旧目录只读兼容。
3. 新版本补库必须自动完成 PCK 提取、程序集留存、带 XML 文档的反编译和索引生成。
4. 版本检查必须同时看清单最低版本、编译引用、本地安装和上游最新版本。
5. 工具应尽量使用 Python 标准库，避免为个人工具再引入包管理依赖。
6. 不能把全部自动化压在提示词上；文件级差异、哈希、版本比较和构建结果应由程序产出。
7. 依赖发现新版本后要通知用户并主动适配；用户还可以在版本之外给出具体改动说明。

## 六、尚未验证

- 尚未在 18 个 mod 上运行自动发现工具；当前观察来自人工只读检查。
- 尚未实际验证「只切换参考程序集即可隔离构建所有 mod」。部分工程可能依赖安装目录中的其他文件或 MSBuild 部署目标。
- 尚未验证如何从本机游戏更新结果和留存版本包中稳定定位每个目标版本文件；实现阶段确认目录结构。

## 七、用户审阅后的修正

2026-12-22 07:22，用户审阅初版 PRD 后确认以下口径：

- 目标版本是必要输入，具体改动说明是可选的针对性输入。
- 游戏更新已经产生目标版本文件，不把「缺少版本来源」列为需求；实际读取失败按执行错误处理。
- 依赖更新要通知用户并主动适配，不能只报告可用更新。
- 报告面向人详细解释；人读得懂，Agent 也能读懂。
- 验收和描述修改由人参与，用户完成后自行调用 AutoRelease；AutoUpdate 不主动交接。
