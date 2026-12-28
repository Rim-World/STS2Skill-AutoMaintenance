这是一个monorepo，里面存放两个skill。

一个用于杀戮尖塔2（SlayTheSpire2）的mod自动维护与更新，一个用于完成mod自动分发、撰写描述文件并确保分发的文件可用。

这两个skill是高度适配本人的使用习惯与工作流的，不保证面对其余工作环境的可用性。

每个技能的源码在各自的 `9.SRC/`，构建产物在 `10.OUTPUT/`。AutoUpdate 初版（r6）已有可运行源码和参考快照、版本差异（支持 `--mod-root` 筛选）、依赖检查三支工具，并已同步安装到本机双用户技能目录（`.dsh\skills` 与 `.agents\skills`）。入口 `SKILL.md` 已精简拆分至 `references/`，第一步统一准备目标版本参考快照与每个目标版本的可运行副本，缺现成可用副本时按用户授权直接新建；开工与两轮审阅先查历史决策和资料，按证据校准 P0/P1，同时保留真实新问题的严重度要求，并继续执行 beta 停用旧版与交付部署规则；修改后按项目规范快速自检、独立审阅 diff、只修 P0/P1、最终验证、整体深入审阅（含返工上限与裁剪口子）、独立文档收口并详细汇报。其余技能仍在建设。

## 本地门禁

仓库使用本地 `pre-commit` 门禁，不依赖云端 CI。纯文档改动走快速检查；代码、脚本或配置改动走全套检查。本机只需要在仓库根目录设置一次：

```powershell
git config core.hooksPath ModAutoUpdate/8.TEST/CI-CD
```

检查范围、启用方法和限制见 [本地 pre-commit 门禁说明](ModAutoUpdate/8.TEST/CI-CD/README.md)。

本仓库采用MIT-NC(no claude)协议开放源码获取。
