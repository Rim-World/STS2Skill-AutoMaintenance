# Changelog

## [0.2.0-dev] - 2027-01-01

### Added

- `SKILL.md` 显式声明 `user-invocable: true`，并写明 DSH 中直接输入 `/mod-auto-release` 调用；模型技能目录继续隐藏本技能。

### Changed

- description 每份 `.md` 的数字改动上限从 10 字节提高到 20 字节，CLI 提示改为读取同一常量。
- 用户显式调用发布流程时，视为已预先授权替换本次选定的同名运行资产；修复包离线核对通过后替换同仓库、同 tag 的同名资产，再在线复核，不再逐次确认。
- README 重写直接覆盖原文件，不生成备份或旧版副本；被删内容从目标仓库的 git 历史查看。
- `github_release.py` 的 `gh` 与 `git` 子进程显式补 `check=False`，通过本地门禁 Pylint 检查，运行行为不变。

### Notes

- 当前为 0.2.0-dev 候选包 r2，12 个技能文件与双安装目录一致；r2 包 24,435 字节，SHA-256 `FA26A96851DC9503B779282CEA2FD7FBC79487EABA00C948AA8F1E1AFC19F28F`。
- 真实试跑完成：更新 `STS2Mod-Character-Mod-Isolation` 双语 README；在线核对发现 `v0.5.8` 资产为散文件布局，修复包离线通过后替换同名资产并在线复核通过。
- 65 项自动化测试覆盖字节护栏、双语 README、发布包、技能规则和安装包一致性；未执行游戏内运行测试。

## [0.1.0-dev] - 2027-01-01

### Added

- 新增手动调用的 `mod-auto-release` 技能及 `description`、`README`、`发布包核对与修复` 三份参考文档。
- 新增 `release.py`：`description snapshot/check`、`readme check`、`release check`（在线 `gh` 与离线 `--zip-file`）、`release package`。
- 新增 65 项自动化测试，覆盖字节护栏、双语 README 结构、发布包安全与逐字节比较、技能规则和安装包一致性。
- 新增 `TOOLS/scripts/sync-skill.ps1`：双目录安装、逐文件 SHA-256 校验和候选 zip 打包。

### Notes

- 当前为 0.1.0-dev 候选包 r2；未经真实 mod 的说明与 README 修改验证，也未做游戏运行验证。
- 已知边界：description 版本号语义选择由 Agent 判断；README 内容边界不能全部自动检查；发布包只核对与本机已安装副本的一致性。
