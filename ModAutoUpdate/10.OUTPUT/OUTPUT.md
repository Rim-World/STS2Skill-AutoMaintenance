# 最终输出产物

本目录用于存放 AutoUpdate 构建后的可分发包。当前保存初版首轮候选包、r2、r3、r4 和按全面审计报告 `009-R` 修复 F-01 至 F-09 后的修订候选包 r5。

> 最后更新：2026-12-25 22:18

| 放入时间 | 名称 | 版本号 | 大小 | 用途 |
|---|---|---|---:|---|
| 2026-12-24 22:50 | [mod-auto-update-0.4.0-dev.zip](mod-auto-update-0.4.0-dev.zip) | 0.4.0-dev | 38.5 KB | 初版首轮候选包（不含后来的初始环境准备说明，保留用于追溯） |
| 2026-12-25 03:37 | [mod-auto-update-0.4.0-dev-r2.zip](mod-auto-update-0.4.0-dev-r2.zip) | 0.4.0-dev | 40.3 KB | 上一修订候选包（曾把可运行副本单列为第零步，已由 r3 取代，保留用于追溯） |
| 2026-12-25 03:52 | [mod-auto-update-0.4.0-dev-r3.zip](mod-auto-update-0.4.0-dev-r3.zip) | 0.4.0-dev | 40.5 KB | 上一修订候选包（统一初始环境准备，已由 r4 取代，保留用于追溯） |
| 2026-12-25 05:36 | [mod-auto-update-0.4.0-dev-r4.zip](mod-auto-update-0.4.0-dev-r4.zip) | 0.4.0-dev | 43.3 KB | 上一修订候选包（补全两轮独立审阅、最终验证与独立文档收口，已由 r5 取代，保留用于追溯） |
| 2026-12-25 22:15 | [mod-auto-update-0.4.0-dev-r5.zip](mod-auto-update-0.4.0-dev-r5.zip) | 0.4.0-dev | 48.4 KB | 当前修订候选包：修复 F-01 至 F-09（`gh` 匿名回退、工程包引用对比、`.csproj` 属性覆盖与条件提示、`diff --mod-root`、PCK 严格 v3、beta 停用旧版、验证与三份部署区分、返工上限与裁剪口子、`SKILL.md` 渐进拆分至 `references/`） |

首轮至 r4 压缩包均含 13 个文件；r5 压缩包包含 15 个文件（新增 `references/runtime-copy.md` 与 `references/review-and-report.md`），根目录均为 `mod-auto-update/`，不含测试脚本、日志或字节码缓存。

- 当前 r5 候选包 49,548 字节，SHA-256：`8AF4298500EFBDF005B20CA546C61315CB2855F3117BA75099F0805F57415ACD`。它的 15 个文件与源码及双安装目录（`.dsh\skills`、`.agents\skills`）逐字节一致，核对见 `8.TEST/0.4.0-dev/logs/051-sync-install-and-package-r5.log`。
- 上一 r4 候选包 44,302 字节，SHA-256：`9B20EE20F4CDF2291AD6D9D2F22B0AFF463692EF2446776D49C558BCED4BBF75`，未被覆盖或修改。
- 上一 r3 候选包 41,471 字节，SHA-256：`9B6A14F3157D4549D4F217ECD947D93EDB95FA1CF5C85BE4F7BB47C687F2C366`，未被覆盖或修改。
- 上一 r2 候选包 41,290 字节，SHA-256：`54504845316BAA831913611D779F6732C65AD2CAEC3900D91492570125E4282E`，未被覆盖或修改。
- 首轮候选包 39,474 字节，SHA-256：`CBD64EE0A30BBF002B672A07A5A4025271C41594D5B00794F1009D8E71EEDC25`，未被覆盖或修改。

本机运行使用已安装的双用户级技能目录（`%USERPROFILE%\.dsh\skills\mod-auto-update` 与 `%USERPROFILE%\.agents\skills\mod-auto-update`），均已同步为 r5。这五个包都是开发候选，用户验收前不称为已验收成品。
