# Changelog

## [0.2.0-dev] - 2027-01-02

### Added

- `SKILL.md` 显式声明 `user-invocable: true`，并写明 DSH 中直接输入 `/mod-auto-release` 调用；模型技能目录继续隐藏本技能。
- 新增「本地仓库背景」与「同步已有本地仓库」：按 `origin` 地址定位已有本地仓库，不得凭仓库名猜目录或另建克隆；工作区干净且落后时仅快进，有本地改动、分叉或失败时保留并报告；修改后正常提交并推送，不得用 GitHub API 绕过本地仓库。
- README 规则明确在已有本地仓库根目录直接修改，并通过该仓库提交并推送允许修改的文件。

### Changed

- description 每份 `.md` 的数字改动上限从 10 字节提高到 20 字节，CLI 提示改为读取同一常量。
- 用户显式调用发布流程时，视为已预先授权替换本次选定的同名运行资产；修复包离线核对通过后替换同仓库、同 tag 的同名资产，再在线复核，不再逐次确认。
- README 重写直接覆盖原文件，不生成备份或旧版副本；被删内容从目标仓库的 git 历史查看。
- `github_release.py` 的 `gh` 与 `git` 子进程显式补 `check=False`，通过本地门禁 Pylint 检查，运行行为不变。

### Notes

- 当前为 0.2.0-dev 候选包 r3，12 个技能文件与双安装目录一致；r3 包 25,511 字节，SHA-256 `3D850BBEB1F691C33226E31ADD6E7F3DA8371FA0DDA0CB2E8B4D6A34B53EDE6F`。r1 与 r2 包保留。
- 真实试跑已完成：`STS2Mod-Character-Mod-Isolation` 双语 README 提交 `c5fd346e409bc05d8e8f582016b42af4eea98887` 已快进到已有本地仓库 `STS2Mod-角色mod屏蔽`，SourceTree 显示 `main` 与 `origin/main` 指向该提交；`v0.5.8` 散文件资产已修复并在线复核通过。
- 66 项自动化测试覆盖字节护栏、双语 README、发布包、本地仓库规则、技能安装与包一致性；未执行游戏内运行测试。

## [0.1.0-dev] - 2027-01-01

### Added

- 新增手动调用的 `mod-auto-release` 技能及 `description`、`README`、`发布包核对与修复` 三份参考文档。
- 新增 `release.py`：`description snapshot/check`、`readme check`、`release check`（在线 `gh` 与离线 `--zip-file`）、`release package`。
- 新增 65 项自动化测试，覆盖字节护栏、双语 README 结构、发布包安全与逐字节比较、技能规则和安装包一致性。
- 新增 `TOOLS/scripts/sync-skill.ps1`：双目录安装、逐文件 SHA-256 校验和候选 zip 打包。

### Notes

- 当前为 0.1.0-dev 候选包 r2；未经真实 mod 的说明与 README 修改验证，也未做游戏运行验证。
- 已知边界：description 版本号语义选择由 Agent 判断；README 内容边界不能全部自动检查；发布包只核对与本机已安装副本的一致性。
