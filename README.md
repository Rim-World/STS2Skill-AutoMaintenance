这是一个monorepo，里面存放两个skill。

一个用于杀戮尖塔2（SlayTheSpire2）的mod自动维护与更新，一个用于完成mod自动分发、撰写描述文件并确保分发的文件可用。

这两个skill是高度适配本人的使用习惯与工作流的，不保证面对其余工作环境的可用性。

每个技能的源码在各自的 `9.SRC/`，构建产物在 `10.OUTPUT/`。AutoUpdate 初版（r11）已有可运行源码和参考快照、版本差异（支持 `--mod-root` 筛选）、依赖检查三支工具，并已同步安装到本机双用户技能目录（`.dsh\skills` 与 `.agents\skills`）。入口 `SKILL.md` 已精简拆分至 `references/`，触发说明聚焦使用场景，覆盖版本适配、修复已有 mod 缺陷或调整行为、参考快照、运行副本、版本差异、依赖检查与只读查询；第一步的副本摘要与契约一致：已有同版本副本默认可用，直接复用，不补做试运行，也不建立启动记录；只有目标版本尚不存在副本目录时，才按用户授权新建，并用 `nomods` 参数完成一次只验证游戏副本自身的简单启动试运行，不加载任何 mod，不测试待维护 mod；不可用或试运行失败时在最终汇报中说明。开工与两轮审阅先查历史决策和资料，按证据校准 P0/P1，同时保留真实新问题的严重度要求，并继续执行 beta 停用旧版与交付部署规则；修改后按项目规范快速自检、独立审阅 diff、只修 P0/P1、最终验证、整体深入审阅（含返工上限与裁剪口子）、独立文档收口并详细汇报。技能还保留并收束「使用反馈」要求：每次使用（含只读查询与只生成快照）都留意自身脚本错误、流程缺陷或改进机会，在最终汇报单列「技能反馈」并附证据；没有发现写「无」，不擅自修改技能或自动上传，也不为寻找反馈额外审查技能；入口附有虚构写法示例。r11 为通过本地门禁 Pylint 4.2.1 做行为不变的源码修正，保留 r10 的全部规则。

ModAutoRelease（`0.2.0-dev` r3）只允许用户显式调用（`disable-model-invocation: true`、`user-invocable: true`），不进入模型技能目录；在 DSH 中直接输入 `/mod-auto-release` 调用。它使用目标 mod 已有的连接远端的本地 Git 仓库，按 `origin` 地址定位，不凭仓库名猜目录，也不另建克隆或下载整仓归档；修改前检查工作区与远端，干净且落后时只快进，有未提交改动、分叉或快进失败时保留现场并报告。它按顺序完成：修改 `description/` 中英文描述文件的当前适配版本号数字，并脚本确保每个 `.md` 只改数字且不超过 20 字节；按 description 更新 `README.md` 与 `README.en.md`，直接覆盖旧文件、不生成备份，顶部互链并补齐仓库结构、构建与所需环境、安装与使用、MITNC 1.0 许可证；核对 GitHub Release 压缩包是否与本机游戏 `mods` 中已安装副本逐字节一致、顶层目录摆放正确。允许的文件改动通过已有本地仓库正常提交并推送，让 SourceTree 显示提交与同步后的远端指针，不用 GitHub API 绕过本地仓库。工具包含 description 快照与检查、README 检查、发布包在线/离线核对和从已安装副本打包；不会自动修改 description 的非数字内容或 README 之外的文件。用户显式调用发布流程时，视为已预先授权替换本次选定的同名运行资产，核对失败后自动生成同名修复包、离线复核、替换同仓库同 tag 的同名资产并再次在线复核；不得替换源码包或其他资产、不得删除资产或改变 tag，用户只要求核对时不替换。已同步安装到 `.dsh\skills\mod-auto-release` 与 `.agents\skills\mod-auto-release`，当前候选包为 [mod-auto-release-0.2.0-dev-r3.zip](ModAutoRelease/10.OUTPUT/mod-auto-release-0.2.0-dev-r3.zip)（25,511 字节，SHA-256 `3D850BBEB1F691C33226E31ADD6E7F3DA8371FA0DDA0CB2E8B4D6A34B53EDE6F`）。66 项自动化测试通过；已有本地仓库 `STS2Mod-角色mod屏蔽` 已快进到 README 提交 `c5fd346e409bc05d8e8f582016b42af4eea98887`，在 SourceTree 核对 `main` 与 `origin/main` 指向一致；`v0.5.8` 的散文件发布资产已修复为同名正确布局，离线与在线复核通过；未修改该仓库 description，未执行游戏实机验证。详见 [ModAutoRelease README](ModAutoRelease/README.md)。

## 本地门禁

仓库使用本地 `pre-commit` 门禁，不依赖云端 CI。纯文档改动走快速检查；代码、脚本或配置改动走全套检查。本机只需要在仓库根目录设置一次：

```powershell
git config core.hooksPath ModAutoUpdate/8.TEST/CI-CD
```

检查范围、启用方法和限制见 [本地 pre-commit 门禁说明](ModAutoUpdate/8.TEST/CI-CD/README.md)。

全套门禁的 Python 静态检查使用本机 `Pylint 4.2.1`，规则在根 `.pylintrc`，依赖固定在 [requirements.txt](ModAutoUpdate/8.TEST/CI-CD/requirements.txt)。替换旧 lint 的记录见 [Pylint 替换核验](ModAutoUpdate/3.DOCS/018-T-门禁Pylint替换核验.md)。

本仓库采用MIT-NC(no claude)协议开放源码获取。
