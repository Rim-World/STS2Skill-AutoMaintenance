# 最终输出登记

本目录保存 ModAutoRelease 技能候选压缩包。压缩包根目录为 `mod-auto-release/`，只含技能源码 13 个文件，不含测试、日志、缓存或本机配置。

> 最后更新：2027-01-02 05:12

| 时间 | 文件名 | 版本 | 大小 | SHA-256 | 说明 |
|---|---|---|---:|---|---|
| 2027-01-01 21:13 | [mod-auto-release-0.1.0-dev-r1.zip](mod-auto-release-0.1.0-dev-r1.zip) | 0.1.0-dev | 23,598 字节 | `7687295186B64EDB2CE6D19B18E37719A6A9C5EDFFDD942283CA41EF3E8CEEF7` | 中间候选包；之后补充描述缺失语言规则与 README 顶部行数边界测试，由 r2 取代 |
| 2027-01-01 21:19 | [mod-auto-release-0.1.0-dev-r2.zip](mod-auto-release-0.1.0-dev-r2.zip) | 0.1.0-dev | 23,699 字节 | `9DE7C8687EA1441B5031A90F35EA908ECD31F420026C9E0F63A9DD94EFA5ACDD` | 上一版候选包；由 0.2.0-dev r1 取代 |
| 2027-01-01 21:47 | [mod-auto-release-0.2.0-dev-r1.zip](mod-auto-release-0.2.0-dev-r1.zip) | 0.2.0-dev | 24,360 字节 | `076B5825FD6D974D63E9982B374810515009DAD24FCE06C86192C1ACE8F60C5C` | 上一候选包；由 r2 取代，保留用于追溯 |
| 2027-01-01 22:39 | [mod-auto-release-0.2.0-dev-r2.zip](mod-auto-release-0.2.0-dev-r2.zip) | 0.2.0-dev | 24,435 字节 | `FA26A96851DC9503B779282CEA2FD7FBC79487EABA00C948AA8F1E1AFC19F28F` | 上一候选包；增加 DSH 手动调用声明与说明，补入门禁 Pylint 检查源码修正；由 r3 取代，保留用于追溯 |
| 2027-01-02 00:25 | [mod-auto-release-0.2.0-dev-r3.zip](mod-auto-release-0.2.0-dev-r3.zip) | 0.2.0-dev | 25,511 字节 | `3D850BBEB1F691C33226E31ADD6E7F3DA8371FA0DDA0CB2E8B4D6A34B53EDE6F` | 上一候选包；增加已有本地仓库背景、快进同步、保留本地改动与正常提交推送规则；源码、双安装目录与包内 12 个文件逐字节一致 |
| 2027-01-02 05:12 | [mod-auto-release-0.3.0-dev-r1.zip](mod-auto-release-0.3.0-dev-r1.zip) | 0.3.0-dev | 31,826 字节 | `D3CAAB44E76454549E81C9A53F7719C63D18B579368FAD9E9D764382F65970A2` | 当前候选包；排除 `.pdb`，新增新版本草稿核对后发布流程；源码、双安装目录与包内 13 个文件逐字节一致 |

当前候选包尚未经用户实机验收。上一版 r3 仍保留为历史候选。本次 r1 已用本机已安装副本验证新版本发布流程，并为 15 个 STS2Mod 仓库重建无 `.pdb` 的 Release；未修改真实 mod 的 description，未执行游戏内运行验证。
