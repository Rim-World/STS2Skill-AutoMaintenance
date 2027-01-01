# 临时文件登记

本文件登记 ModAutoRelease 项目内的临时文件。测试日志留在被忽略的 `8.TEST/<版本>/logs/`，系统临时目录中的快照与修复包见 [out-of-project.md](out-of-project.md)。

> 最后更新：2027-01-02 00:25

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
