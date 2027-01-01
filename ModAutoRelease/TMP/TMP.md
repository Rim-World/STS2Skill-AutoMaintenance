# 临时文件登记

本文件登记 ModAutoRelease 项目内的临时文件。测试日志留在被忽略的 `8.TEST/<版本>/logs/`，系统临时目录中的快照与修复包见 [out-of-project.md](out-of-project.md)。

> 最后更新：2027-01-02 05:52

## 0.3.0-dev

| 文件名 | 创建时间 | 是否清理 | 文件大小（KB） | 用途 | 引用和复用 |
|---|---|---|---:|---|---|
| `0.3.0-dev/migrate_public_releases.py` | 2027-01-02 04:58 | 否 | 24.7 | 一次性公开 Release 盘点、清理、重建与核验脚本 | 是 |
| `0.3.0-dev/release-inventory-before-cleanup.json` | 2027-01-02 04:59 | 否 | 151.7 | 清理前 18 个仓库的 Release、附件与仓库状态清单 | 是 |
| `0.3.0-dev/migration-run.log` | 2027-01-02 05:00 | 否 | 31.5 | 15 个仓库的删除、发布、核对与回读运行记录 | 是 |
| `0.3.0-dev/verification-after-cleanup.json` | 2027-01-02 05:06 | 否 | 16.0 | 清理后 18 个仓库逐附件核验结果 | 是 |
| `0.3.0-dev/audit_public_releases.py` | 2027-01-02 05:39 | 否 | 22.1 | 公开附件隐私与内容审计脚本，解析 ZIP、PCK 与 PE 调试目录 | 是 |
| `0.3.0-dev/public-package-audit.json` | 2027-01-02 05:47 | 否 | 97.2 | 最终审计结果：附件成员、PE 调试路径、PCK 条目与隐私扫描 | 是 |
| `0.3.0-dev/public-package-audit-final.log` | 2027-01-02 05:47 | 否 | 6.2 | 最终审计运行日志 | 是 |

## 0.2.0-dev

| 文件名 | 创建时间 | 是否清理 | 文件大小（KB） | 用途 | 引用和复用 |
|---|---|---|---:|---|---|
| `0.2.0-dev/CharacterModIsolation-0.5.8.zip` | 2027-01-01 22:33 | 否 | 1,300.2 | 目标仓库修复前发布包副本，用于确认原资产布局与哈希 | 是 |
| `0.2.0-dev/target-publish/blob-README.md.json` | 2027-01-01 22:36 | 否 | 11.1 | Git Data API 的中文 README blob 请求体 | 否 |
| `0.2.0-dev/target-publish/blob-README.en.md.json` | 2027-01-01 22:36 | 否 | 12.7 | Git Data API 的英文 README blob 请求体 | 否 |
| `0.2.0-dev/target-publish/tree.json` | 2027-01-01 22:36 | 否 | 0.3 | Git Data API 的目录树请求体 | 否 |
| `0.2.0-dev/target-publish/commit.json` | 2027-01-01 22:36 | 否 | 0.2 | Git Data API 的提交请求体 | 否 |
| `0.2.0-dev/target-publish/ref.json` | 2027-01-01 22:36 | 否 | 0.1 | Git Data API 的 `main` 引用更新请求体 | 否 |
| `0.2.0-dev/rejected-r3-with-local-user-path.zip` | 2027-01-02 00:16 | 否 | 24.9 | 首个 r3 草稿包含真实本机用户目录名；改用 `%USERPROFILE%` 后移入 TMP，不作为交付包 | 否 |

## 0.1.0-dev

| 文件名 | 创建时间 | 是否清理 | 文件大小（KB） | 用途 | 引用和复用 |
|---|---|---|---:|---|---|
