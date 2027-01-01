---
name: mod-auto-release
description: 仅由用户手动调用的《杀戮尖塔 2》mod 发布技能：最小修改中英文创意工坊描述中的适配版本号，更新双语 README，核对运行包与本机已安装 mod 一致，并用新标签和草稿流程发布不含 .pdb 的新版本。
disable-model-invocation: true
user-invocable: true
---

# ModAutoRelease：《杀戮尖塔 2》mod 发布

本技能只允许用户显式调用，模型不得自动触发。模型技能目录不提供本技能；在 DSH 中直接输入 `/mod-auto-release` 调用，未出现在模型技能目录属于设计行为。只能在用户点名调用后使用。

本技能服务本人的发布流程：修改 `description/` 中的适配游戏版本号，按 description 更新 GitHub 的中英文 README，核对运行包并用新的标签和 GitHub Release 发布新版本。技能不负责制作 mod、构建 mod、启动游戏或上传 Steam 创意工坊；也不提供通用环境适配。

## 本地仓库背景

目标 mod 通常已经有一个连接 GitHub 远端的本地 Git 仓库，通常位于 `%USERPROFILE%\Desktop\Mod\`。本地目录名可以与 GitHub 仓库名不同：例如 GitHub 仓库 `STS2Mod-Character-Mod-Isolation` 对应的本地目录是 `STS2Mod-角色mod屏蔽`。已有本地仓库包含完整工作区和远端信息，不需要重新克隆，也不需要下载整仓归档。

以已有本地仓库作为唯一的仓库文件入口，直接在其中读取、修改、提交和推送。不得仅凭 GitHub 仓库名猜本地目录名，也不得因为没有找到同名目录就另建克隆。按 `git remote -v` 的 `origin` 地址或用户指引定位已有本地仓库。

## 同步已有本地仓库

1. 在目标仓库根目录运行 `git status --short --branch` 与 `git remote -v`，确认当前分支、工作区、上游和远端地址。
2. 运行 `git fetch origin`，再比较本地分支与对应上游。工作区干净且当前分支只落后于 `origin/main` 时，运行 `git merge --ff-only origin/main`。当前分支不是 `main` 时，改用该分支对应的上游引用。
3. 工作区有未提交改动、分支已分叉或无法快进时，保留现场并向用户报告。不得覆盖、重置或丢弃用户改动，不得强制推送，也不得另建克隆绕过。
4. 修改只写入已有本地仓库。完成并通过检查后，只暂存本次允许修改的文件，通过该仓库正常运行 `git commit` 与 `git push`，再核对本地与上游指向同一提交。用户明确只要求检查或不要提交时，按用户要求执行。
5. 推送失败时保留本地提交并向用户报告。不得跳过提交钩子，不得用 GitHub API 直接写远端来绕过本地仓库，也不得在本地提交失败时改用 API 写入。
6. GitHub Release 的核对、打包与新版本发布仍按第三步处理；这类操作不写入 Git 工作树，不属于仓库文件修改。

## 开工前

1. 按「本地仓库背景」定位目标 mod 的已有本地仓库，按「同步已有本地仓库」检查并快进；再读该仓库及其上级的 `AGENTS.md`，确认哪些文件允许修改。
2. 确定目标 mod 仓库根目录、本次要适配的游戏版本，以及用户要求的范围。用户只要求核对发布包或只要求写 README 时，只做该范围；不得自行扩大。
3. 确认本次是否是完整发布流程：完整流程依次执行 description、README、发布包三步。
4. 在技能目录中用 `python scripts/release.py ...` 运行工具。工具只使用 Python 标准库；在线核对额外使用本机 `gh`。

本技能在本地只可修改两类文件：

- `description/` 下现有 `.md` 文件中的版本号数字。
- 目标 mod 根目录的 `README.md` 与 `README.en.md`。

除此之外不得修改 LICENSE、manifest、源码、配置、`10.OUTPUT` 或其他文件。

在用户显式调用本技能执行发布流程时，可以为新版本创建新的 tag 与 GitHub Release。已有 tag 不得覆盖，旧 Release 的资产不得删除或替换。

## 第一步：description 最小修改

开始任何修改前，先保存快照：

```powershell
python scripts/release.py description snapshot --mod-root "<目标 mod 仓库>"
```

阅读 [description 规则](references/description规则.md)，再读 `description/` 下两种语言的描述文件。只修改描述当前支持版本的版本号数字，使其反映用户指定的目标版本。

- `description/` 目录、中文描述或英文描述缺失时，不得新建或补写描述文件，先向用户报告。
- 不得修改文字、标点、空白、换行、链接或其他数字。
- 不得批量替换历史版本号；不确定是哪一处时，先问用户。
- 每个 `.md` 文件的数字改动合计不得超过 20 字节。
- 如果必要修改会超过 20 字节或需要改数字以外的内容，不要修改，直接向用户报告。
- 发现其他问题时不得修改，在最终汇报中列出。

修改完成后运行：

```powershell
python scripts/release.py description check --mod-root "<目标 mod 仓库>"
```

退出码为 0 才可继续；非 0 时停止后续修改，报告工具输出，不得回滚或绕过检查。

## 第二步：中英文 README

先读 [README 规则](references/README规则.md)。以修改后的对应语言 description 为内容底稿，更新目标 mod 根目录的 `README.md`（中文，默认）与 `README.en.md`（英文）。缺少英文时必须创建；缺少中文时也创建。

两个 README 顶部都必须有互相可点击的语言切换链接。README 必须包含与仓库事实一致的这四类补充内容：

- 仓库结构；
- 构建与所需环境；
- 安装与使用；
- 许可证（MITNC 1.0，链接到 <https://github.com/the-shop/mitnc>）。

不得在 README 中擅自新增防御性写作、限制与测试声明、额外版本信息或更新日志，也不得保留旧 README 中 description 没有的这些内容。重写 README 时直接覆盖原文件，不生成备份或旧版副本；被删除的旧内容从目标仓库的 git 历史查看。仓库结构、构建命令和环境必须从目标仓库实际文件核实；无法确认时向用户报告，不得编造。

完成后运行：

```powershell
python scripts/release.py readme check --mod-root "<目标 mod 仓库>"
```

退出码非 0 时修正 README 后重跑。工具给出的警告需要人工确认没有新增禁止内容。

## 第三步：核对发布包与发布新版本

先读 [发布包核对与发布](references/发布包核对与发布.md)。确定游戏 `mods` 目录中对应的、实际安装并测试过的 mod 文件夹（通常在主游戏目录下的 `mods/<mod 文件夹>`），把它作为基准。发布包必须排除 `.sts2-workshop-uploader/` 与 `.pdb` 调试符号；zip 内出现 `.pdb` 按多余文件失败。

只核对已有发布包时，不创建 tag 或 Release，也不修改远端：

```powershell
python scripts/release.py release check --mod-root "<目标 mod 仓库>" --installed-mod "<mods 目录下的已安装 mod 文件夹>" [--tag "<tag>"] [--asset "<资产名>"]
```

离线核对本地 zip：

```powershell
python scripts/release.py release check --zip-file "<本地 zip>" --installed-mod "<已安装 mod 文件夹>"
```

核对要求：压缩包必须为单一顶层文件夹，名称与已安装文件夹相同；压缩包内运行文件与已安装 mod 的运行文件（排除 `.sts2-workshop-uploader/` 与 `.pdb`）不多不少、逐字节一致。核对通过不等于实际启动过游戏；最终汇报必须区分这两件事。

发布新版本时，先在已有本地仓库中提交并推送本次内容，再确认已安装 mod 清单的 `version` 与本次要发布的版本一致。运行：

```powershell
python scripts/release.py release publish --mod-root "<目标 mod 仓库>" --installed-mod "<mods 目录下的已安装 mod 文件夹>" --notes-file "<更新说明文件>"
```

`release publish` 自动创建新标签（默认 `v<清单版本>`）和草稿 Release，从已安装副本打包（自动排除 `.sts2-workshop-uploader/` 与 `.pdb`），上传后下载草稿资产做发布前核对，只有通过才发布；发布后再下载资产做发布后回读。标签在本地或远端已存在时命令失败，不得覆盖或复用旧 tag。发布前核对失败时命令会删除本次草稿和新标签；发布后回读失败时保留已发布 Release 并向用户报告。

新版本必须使用新 tag 和新 Release。不得删除、替换已发布 Release 的资产；需要修正内容时发布新版本。用户明确只要求核对时只报告，不创建或修改任何 GitHub Release。候选包不合格时只能从已安装副本重新打包，再完整执行发布流程。

## 最终汇报

汇报必须写清：

1. 实际修改的文件及改动内容（description 的哪些版本数字、README 的哪些文件）。
2. description 检查与 README 检查的结果；没有实际执行的检查写「未验证」。
3. 在 description 中发现但未修改的其他问题、位置与建议。
4. 发布包核对结果；若失败，列出具体差异；若未核对，说明原因。
5. 是否创建了新的 GitHub Release；创建时写明 tag、Release 地址、资产名、文件数、排除的 `.pdb` 数量、发布前草稿核对结果和发布后回读结果；未创建时写「未创建」。同时说明旧 tag 与旧 Release 资产未改动；只核对时写清核对结果。
6. 未执行游戏实机验证时明确写「未验证：游戏内运行」。
7. 目标本地仓库路径、同步结果、提交号，以及是否已推送并与上游一致。
