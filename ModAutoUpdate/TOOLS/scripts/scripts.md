# 自写脚本登记

本文件登记 `TOOLS/scripts/` 下单独使用的开发与维护辅助脚本。技能交付物的运行源码仍位于 `9.SRC/mod-auto-update/`。

| 脚本文件 | 放入时间 | 用途 | 依赖工具或组合使用 |
|---|---|---|---|
| `sync-skill.ps1` | 2026-12-25 22:14 | 将 `9.SRC/mod-auto-update` 同步安装到本机 `%USERPROFILE%\.dsh\skills\mod-auto-update` 与 `%USERPROFILE%\.agents\skills\mod-auto-update`，可选打包候选 ZIP 并逐文件校验 SHA-256 | PowerShell 5.1 / 7+、.NET `System.IO.Compression`、Windows 回收站 Shell API |
