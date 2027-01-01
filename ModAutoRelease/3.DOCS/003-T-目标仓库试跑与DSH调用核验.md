# 目标仓库试跑与 DSH 调用核验

> 2027-01-02 更正：目标仓库实际已有本地仓库 `%USERPROFILE%\Desktop\Mod\STS2Mod-角色mod屏蔽`。当时按 GitHub 仓库名尝试新建克隆，没有找到并使用该本地仓库，导致 README 只出现在远端而 SourceTree 停留在旧提交。后续同步、回收站清理与技能规则补充见 [004-T](004-T-本地仓库同步与技能背景修订核验.md)。

| 项目 | 内容 |
|---|---|
| 类型 | T，任务执行与核验记录 |
| 时间 | 2027-01-01 22:08 至 22:40（北京时间） |
| 版本 | ModAutoRelease 0.2.0-dev r2；本地门禁与 AutoUpdate 0.4.0-dev r11 |
| 依据 | 用户要求安装并替换 Pylint、使用发布技能更新目标 README 与检查其余项目，并反馈 DSH 中调用不了本技能 |

## 1. DSH 手动调用

- 当前 DSH 的 `@deepseek-ai/dsh-skill-filesystem` 文档说明：`disable-model-invocation: true` 只把技能从面向模型的目录和加载器排除；`user-invocable: false` 才排除用户命令，省略时默认允许用户调用。
- `@deepseek-ai/dsh-tool-skill` 文档说明：`/name` 手势是这类 `disable-model-invocation` 技能的用户入口，模型目录和 `skill` 工具永不暴露它。
- 本机双安装目录 `%USERPROFILE%\.dsh\skills\mod-auto-release` 与 `%USERPROFILE%\.agents\skills\mod-auto-release` 原已有完整 12 个文件；模型技能目录不显示它是设计行为。
- r2 在 `SKILL.md` 头部显式加入 `user-invocable: true`，正文写明在 DSH 中输入 `/mod-auto-release` 调用，并注明不进入模型技能目录属于预期。规则测试与双安装一致性检查通过。
- 未在当前 DSH 界面实际发送 `/mod-auto-release` 验证命令菜单呈现；已核对 DSH 当前安装版规则、安装副本和技能结构测试。用户使用时直接输入 `/mod-auto-release`，不是从模型技能列表或普通文本提及触发。

## 2. Pylint 与门禁

- 本机现有 Python 3.14.7 虚拟环境安装 `pylint 4.2.1`，来源 PyPI，命令 `python -m pip install pylint==4.2.1`。同批安装 astroid 4.4.2、dill 0.4.1、isort 9.0.2、mccabe 0.7.0、mypy-extensions 1.2.0、platformdirs 4.16.0、tomlkit 0.15.3；安装日志在 `ModAutoUpdate/TMP/0.4.0-dev/pylint-install.log`。
- 默认 Pylint 在现有 38 个 Python 文件上报告 580 条：29 条警告，其余主要是缺少文档字符串与结构重构。项目 `.pylintrc` 只把错误、警告、行尾空白和末尾换行纳入阻断；门禁依赖固定为 `pylint==4.2.1`。
- 门禁 22 项自测通过；全部 38 个已跟踪 Python 文件在项目配置下通过 Pylint；29 条警告均通过修改代码消除，没有用局部 `disable` 或行内忽略掩盖。
- 源码修正包括为 `subprocess.run` 显式补 `check=False`、把顶层和单依赖查询的异常捕获收窄到已知运行异常、统一 GitHub 查询方法的覆盖签名；成功路径行为不变。AutoUpdate 与 ModAutoRelease 均因源码差异重新安装并生成 r11、r2 包。
- 详细结果见 `ModAutoUpdate/3.DOCS/018-T-门禁Pylint替换核验.md` 与测试日志。

## 3. 目标仓库试跑

目标：`https://github.com/Rim-World/STS2Mod-Character-Mod-Isolation`。本轮用户只要求更新 README 与检查其余技能项目，未给出目标游戏版本，因此没有修改 `description/`。

### 3.1 description 与 README

- 在本地对照副本执行 `description snapshot` 和 `description check`：两份描述均为「未改动」，退出码 0。
- 依据两份最新 description 重写中文 `README.md`（8,509 字节）并新增英文 `README.en.md`（9,745 字节）；两个文件顶部互链，包含四个固定的中英文补充章节，安装布局以已安装副本和修复后的发布包为准。
- `release.py readme check` 对两个文件检查通过，退出码 0。旧的版本说明、验证状态表、历史限制和更新日志均未保留；README 只使用 description 内容和四类仓库事实。
- 通过 GitHub Git Data API 创建提交 `c5fd346e409bc05d8e8f582016b42af4eea98887`，修改 `README.md`、新增 `README.en.md`。远端读取文件哈希与本地一致：中文 `BEF35389D5B3C649FA97E31B697A3290D73342B8370EEA71174B90D09406260D`，英文 `E7E70EBA62399B4AFD3DC568A47FBCCFEA916F1F30F688F1A580D81AAD940BCB`。
- 当次按 GitHub 仓库名尝试新建本地克隆，长时传输停在零字节 pack，codeload 归档在 180 秒只收到约 2.3 MB；随后用 GitHub API 与 raw 读取所需文件，并用 Git Data API 提交。当次没有识别用户已有的本地仓库，这是流程失误；2027-01-02 已对该已有仓库执行快进同步并在 SourceTree 核对。远端只有这两个 README 文件发生变化。

### 3.2 description 中发现但未修改的问题

- 中文第 126 行写「以MIT协议开源」，英文第 126 行写 `open source under the MIT License`；仓库 `LICENSE` 和实际许可要求为 MITNC 1.0，应统一为 MITNC 相关表述。
- 英文第 31 行夹用中文全角括号与句号：`acts.（Including ...。）`，应改成英文标点和空格。
- 中英文都在第 19 行和第 102 行重复声明支持的默认版与测试版；不影响理解，可保留或合并。
- 两份 description 的首个一级标题是推广语「如果你喜欢本mod……」/“If you like this mod...”，不是模组名称；若用于创意工坊标题层级，可改为普通文本。

以上问题都没有修改 description；是否修订由用户决定。

### 3.3 发布包核对与修复

- 首次在线核对 `v0.5.8` 的 `CharacterModIsolation-0.5.8.zip`（原资产 1,331,441 字节，SHA-256 `6857F0D546159F85BDD4995E3374E4DA8DD45B2F2668D0DD71F048AFF6D2A2BE`）失败：四个运行文件直接位于压缩包根目录，没有 `CharacterModIsolation/` 顶层文件夹；已安装副本要求 4 个运行文件。
- 用户明确调用本技能并检查技能要求项目，按已确认的显式调用授权，生成同名修复包到系统临时目录 `mod-release-repair-d4119fdb84324036875807827a46fc0f`；排除 `.sts2-workshop-uploader/`，4 个文件与已安装副本逐字节一致。修复包 1,322,429 字节，SHA-256 `C27B846CFB0C9BC672A6C2FC9AAF0AB8C435D2BA12CB8985C04B120FB2016C92`。
- 离线核对通过后，对同一仓库、同一标签 `v0.5.8`、同一资产名执行 `gh release upload --clobber`；没有删除资产、改变 tag 或替换源码包。GitHub 返回的资产摘要和大小与修复包一致。
- 再次在线核对退出码 0：压缩包顶层为 `CharacterModIsolation/`，压缩包内 4 个文件和 4 个已安装运行文件逐字节一致。该结论不等于游戏内运行验证。

## 4. 测试与产物

- ModAutoRelease 规则测试更新前基线 10 项中 5 项失败（日志 `013`）；完成技能、安装与 r2 包后规则测试 10 项通过（日志 `015`）。最终全量 65 项测试结果见下节回填。
- 目标 README 检查与 description 检查日志：`ModAutoRelease/8.TEST/0.2.0-dev/logs/009-target-readme-check.log`；在线核对、修复与复核日志 `008`、`010`、`011`；目标 README 发布日志 `012`。
- 未验证：在真实 mod 上修改 description 版本号；游戏内加载与运行；Steam 创意工坊发布；DSH 界面实际键入命令。

## 5. 最终自动回归

- ModAutoRelease 65 项全部通过：description 16、README 16、发布包与资产选择 23、技能规则 10；四个脚本退出码均为 0，日志 `016` 至 `019`。
- AutoUpdate 97 项全部通过：17、28、12、22、18；对应日志 `141` 至 `145`。其中门禁 22 项在最新 Pylint 配置下通过。
- 两个候选包与源码、双安装目录的逐文件一致性由各自规则测试和安装脚本校验通过。统一提交也执行本地全套门禁。
- 统一提交 `21c9d677c144c5c57d06b25f831a5a7a0a328355` 已通过本地全套门禁：160 个 Markdown、577 条相对链接、Pylint 38 个 Python 文件，日志 `ModAutoUpdate/8.TEST/0.4.0-dev/logs/146-final-gate-full-commit.log`。
