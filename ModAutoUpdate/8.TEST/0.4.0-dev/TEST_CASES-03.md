# 测试用例第三组（审计修复 F-01 至 F-09）

> 编写时间：2026-12-25 22:10
> 对应计划：[012-S-修复全面审计高价值问题](../../2.PLANS/012-S-修复全面审计高价值问题.md)
> 原则：先列出失败方式与验收基准，再修改代码。

## F-01：`gh` 失败回退匿名 HTTPS

| 编号 | 失败方式 / 场景 | 预期结果 |
|---|---|---|
| T3-01 | `gh` 存在但未登录或返回 HTTP 401/退出码 1，匿名 HTTPS 返回 200 | 自动回退到匿名 HTTPS；返回 `status="ok"`，保留 `fallback_note` 并在报告中可见 |
| T3-02 | `gh` 返回 HTTP 404（无正式 Release） | 不触发匿名 HTTPS 重复请求 404；直接按原逻辑查询 tags |
| T3-03 | `gh` 失败且匿名 HTTPS 也失败 | 返回 `status="unknown"`，`error` 同时包含 `gh` 与匿名 HTTPS 失败信息 |

## F-02：工程引用与本机安装版本拆分对比

| 编号 | 失败方式 / 场景 | 预期结果 |
|---|---|---|
| T3-04 | 本机依赖与上游同为 `0.6.26`，但 `.csproj` 的 `PackageReference` 为 `0.6.19`、`min_version` 为 `0.6.19` | `status` 仍为 `current`（兼容 SP-208）；`outdated_compile_refs` 记录落后包；报告展示工程引用对比与落后提醒，总体结论不误导为“全部未落后” |
| T3-05 | 本机、上游、`PackageReference` 与 `min_version` 均为 `0.6.26` | `outdated_compile_refs` 为空，报告不产生落后警告 |

## F-03：`.csproj` 属性覆盖顺序与条件属性提示

| 编号 | 失败方式 / 场景 | 预期结果 |
|---|---|---|
| T3-06 | 同一 `.csproj` 先无条件设 `RitsuLibCompatTarget=0.111.0`，后无条件覆盖为 `0.115.0` | 展开结果使用后定义值 `0.115.0` |
| T3-07 | `.csproj` 含带 `Condition` 的 `<PropertyGroup>` 或属性，且目录树存在 `Directory.Build.props` | 保留无条件优先/条件兜底的展开结果，并在 `report.notes` 明确提示未求值条件属性及存在 `Directory.Build.props` |

## F-04：`diff --mod-root` 面向目标 mod 的只读筛选

| 编号 | 失败方式 / 场景 | 预期结果 |
|---|---|---|
| T3-08 | 对含多类差异的完整快照运行 `diff <old> <new> --mod-root <mod>` | 退出码 0；同时显示全量计数与筛选命中计数；仅列出被目标 mod 引用的源码、本地化键与资源路径；包含静态筛选边界说明；不修改 mod 与快照目录 |
| T3-09 | `--mod-root` 指向不存在目录或普通文件 | 退出码 2（参数错误），不写报告文件 |
| T3-10 | `--mod-root` 与 `--output` 组合使用 | 完整筛选报告写入新文件，标准输出只打印摘要与路径 |

## F-05：PCK 版本严格校验与统一版本解析

| 编号 | 失败方式 / 场景 | 预期结果 |
|---|---|---|
| T3-11 | PCK 头部 `pack_version` 为 4 或 2 | `read_pck_index` 抛出 `PckError`，明确指出仅支持格式版本 3 |
| T3-12 | `versions.parse_version_core` 与 `version_at_least` 统一供 `snapshots` 使用 | `0.115.0` 与 `0.115.0-beta.1` 判定满足 `(0, 115, 0)`，`0.114.9` 判定不满足 |

## F-06 至 F-09：技能结构、规则对齐与双目录安装

| 编号 | 验证项 | 预期结果 |
|---|---|---|
| T3-13 | `SKILL.md` 精简拆分与两个 `references/` 文件完整 | `SKILL.md` 控制在 160 行以内；`references/runtime-copy.md` 与 `references/review-and-report.md` 存在且含审阅提示词模板、三份部署、存档降级提示、beta 停用旧版、返工上限与裁剪口子，且保留四处既有人工措辞 |
| T3-14 | 双目录同步安装与 r5 压缩包完整性 | `.dsh\skills\mod-auto-update`、`.agents\skills\mod-auto-update`、`9.SRC/mod-auto-update` 与 `mod-auto-update-0.4.0-dev-r5.zip` 全量文件逐字节 SHA-256 一致；旧候选包哈希未变 |
