# 最终输出产物

本目录用于存放 AutoUpdate 构建后的可分发包。当前保存首轮候选包、r2 至 r11，以及清除公开路径并加强隐私门禁后的 r12。

> 最后更新：2027-01-02 04:16

| 放入时间 | 名称 | 版本号 | 大小 | 用途 |
|---|---|---|---:|---|
| 2026-12-24 22:50 | [mod-auto-update-0.4.0-dev.zip](mod-auto-update-0.4.0-dev.zip) | 0.4.0-dev | 38.5 KB | 初版首轮候选包（不含后来的初始环境准备说明，保留用于追溯） |
| 2026-12-25 03:37 | [mod-auto-update-0.4.0-dev-r2.zip](mod-auto-update-0.4.0-dev-r2.zip) | 0.4.0-dev | 40.3 KB | 上一修订候选包（曾把可运行副本单列为第零步，已由 r3 取代，保留用于追溯） |
| 2026-12-25 03:52 | [mod-auto-update-0.4.0-dev-r3.zip](mod-auto-update-0.4.0-dev-r3.zip) | 0.4.0-dev | 40.5 KB | 上一修订候选包（统一初始环境准备，已由 r4 取代，保留用于追溯） |
| 2026-12-25 05:36 | [mod-auto-update-0.4.0-dev-r4.zip](mod-auto-update-0.4.0-dev-r4.zip) | 0.4.0-dev | 43.3 KB | 上一修订候选包（补全两轮独立审阅、最终验证与独立文档收口，已由 r5 取代，保留用于追溯） |
| 2026-12-25 22:15 | [mod-auto-update-0.4.0-dev-r5.zip](mod-auto-update-0.4.0-dev-r5.zip) | 0.4.0-dev | 48.4 KB | 上一修订候选包（修复 F-01 至 F-09，当前已由 r6 取代，保留用于追溯） |
| 2026-12-29 05:53 | [mod-auto-update-0.4.0-dev-r6.zip](mod-auto-update-0.4.0-dev-r6.zip) | 0.4.0-dev | 50.1 KB | 上一修订候选包（每个目标版本准备可运行副本、历史资料核对与 P0/P1 定级校准；已由 r7 取代，保留用于追溯） |
| 2026-12-29 06:28 | [mod-auto-update-0.4.0-dev-r7.zip](mod-auto-update-0.4.0-dev-r7.zip) | 0.4.0-dev | 50.9 KB | 上一修订候选包（建立副本时用 `nomods` 简单启动试运行，旧副本补做与通过记录复用；已由 r8 取消启动记录门槛，保留用于追溯） |
| 2026-12-29 06:55 | [mod-auto-update-0.4.0-dev-r8.zip](mod-auto-update-0.4.0-dev-r8.zip) | 0.4.0-dev | 50.7 KB | 上一修订候选包（已有同版本副本默认可用、取消启动记录门槛；已由 r9 新增技能使用反馈要求，保留用于追溯） |
| 2027-01-01 18:53 | [mod-auto-update-0.4.0-dev-r9.zip](mod-auto-update-0.4.0-dev-r9.zip) | 0.4.0-dev | 51.6 KB | 上一修订候选包（所有使用场景新增「使用反馈」；已由 r10 收束触发说明、入口和反馈示例，保留用于追溯） |
| 2027-01-01 19:34 | [mod-auto-update-0.4.0-dev-r10.zip](mod-auto-update-0.4.0-dev-r10.zip) | 0.4.0-dev | 51.9 KB | 上一修订候选包：由 r11 取代；保留 r10 的入口、反馈与副本规则用于追溯 |
| 2027-01-01 22:39 | [mod-auto-update-0.4.0-dev-r11.zip](mod-auto-update-0.4.0-dev-r11.zip) | 0.4.0-dev | 51.9 KB | 当前修订候选包：规则与 r10 相同；为通过本地门禁 Pylint 4.2.1 做行为不变的源码修正（显式 `check=False`、异常范围与覆盖签名） |
| 2027-01-02 04:16 | [mod-auto-update-0.4.0-dev-r12.zip](mod-auto-update-0.4.0-dev-r12.zip) | 0.4.0-dev | 51.2 KB | 当前修订候选包：示例路径改用占位用户名；重建包并同步双安装；候选包历史已清洗真实用户目录 |

首轮至 r4 压缩包均含 13 个文件；r5 至 r12 压缩包包含 15 个文件（`references/runtime-copy.md` 与 `references/review-and-report.md` 在内），根目录均为 `mod-auto-update/`，不含测试脚本、日志或字节码缓存。

- 当前 r12 候选包 52,441 字节，SHA-256：`49B634D3279B0C3A3738E62D85A673173253D3DACF66570C3302C69BDDEF6E51`。它的 15 个文件与源码及双安装目录（`.dsh\skills`、`.agents\skills`）逐字节一致，核对见 `8.TEST/0.4.0-dev/logs/157-sync-install-package-r12.log`。
- 上一 r11 候选包 53,166 字节，SHA-256：`F1A2A9294FB18DCBB4C1FBBD4BA5378E13143E84B69DF09264C5A0AE056EDA7B`；历史清洗后包内示例路径为占位符。
- 上一 r10 候选包 53,102 字节，SHA-256：`5D6FD64AA5E281651D5A73A13036FF0F3881CAA569A11C2F5ECB8C28E0B22D4D`，历史清洗后哈希已更新。
- 上一 r9 候选包 52,870 字节，SHA-256：`A3AD89334CA02803EEC5707F380538D447143C22C9BE3499BDA104430BA9D8C0`，历史清洗后哈希已更新。
- 上一 r8 候选包 51,887 字节，SHA-256：`D7528107F6A1DB6E37B32FD80673F53BB68A810D46909B9B48D0C6A34ADFC9E9`，历史清洗后哈希已更新。
- 上一 r7 候选包 52,097 字节，SHA-256：`6E0D97B06C66043329BD76C0C299B0C28675F94CE6440DF4C04C0EF212794A28`，历史清洗后哈希已更新。
- 上一 r6 候选包 51,300 字节，SHA-256：`BBC9B44247B432F0C33A430AA6FE6DD3C46E427DFB42B2F4801697C7D8304870`，历史清洗后哈希已更新。
- 上一 r5 候选包 49,545 字节，SHA-256：`C327430242CAF5A4D48AA70FBCE381EED770C473AB7647E4378A905E672905A4`，历史清洗后哈希已更新。
- 上一 r4 候选包 44,302 字节，SHA-256：`9B20EE20F4CDF2291AD6D9D2F22B0AFF463692EF2446776D49C558BCED4BBF75`，未被覆盖或修改。
- 上一 r3 候选包 41,471 字节，SHA-256：`9B6A14F3157D4549D4F217ECD947D93EDB95FA1CF5C85BE4F7BB47C687F2C366`，未被覆盖或修改。
- 上一 r2 候选包 41,290 字节，SHA-256：`54504845316BAA831913611D779F6732C65AD2CAEC3900D91492570125E4282E`，未被覆盖或修改。
- 首轮候选包 39,474 字节，SHA-256：`CBD64EE0A30BBF002B672A07A5A4025271C41594D5B00794F1009D8E71EEDC25`，未被覆盖或修改。

2027-01-02 为清除公开路径，r5 至 r11 包内 `SKILL.md` 的示例路径改为占位符并重建压缩包。文件名、版本与其余成员不变，旧哈希不再适用，本文件和受影响的核验记录已更新。该次清理还重写了 Git 历史，重写前的提交号已失效。

本机运行使用已安装的双用户级技能目录（`%USERPROFILE%\.dsh\skills\mod-auto-update` 与 `%USERPROFILE%\.agents\skills\mod-auto-update`），均已同步为 r12。这些包都是开发候选，用户验收前不称为已验收成品。
