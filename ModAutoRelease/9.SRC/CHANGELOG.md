# Changelog

## [0.1.0-dev] - 2027-01-01

### Added

- 新增手动调用的 `mod-auto-release` 技能及 `description`、`README`、`发布包核对与修复` 三份参考文档。
- 新增 `release.py`：`description snapshot/check`、`readme check`、`release check`（在线 `gh` 与离线 `--zip-file`）、`release package`。
- 新增 65 项自动化测试，覆盖字节护栏、双语 README 结构、发布包安全与逐字节比较、技能规则和安装包一致性。
- 新增 `TOOLS/scripts/sync-skill.ps1`：双目录安装、逐文件 SHA-256 校验和候选 zip 打包。

### Notes

- 当前为 0.1.0-dev 候选包 r2；未经真实 mod 的说明与 README 修改验证，也未做游戏运行验证。
- 已知边界：description 版本号语义选择由 Agent 判断；README 内容边界不能全部自动检查；发布包只核对与本机已安装副本的一致性。
