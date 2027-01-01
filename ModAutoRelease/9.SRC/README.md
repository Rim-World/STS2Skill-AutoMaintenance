# ModAutoRelease 源码说明

## 目录结构

```text
9.SRC/
├─ CHANGELOG.md
├─ README.md
└─ mod-auto-release/
   ├─ SKILL.md
   ├─ references/
   │  ├─ description规则.md
   │  ├─ README规则.md
   │  └─ 发布包核对与发布.md
   └─ scripts/
      ├─ release.py
      └─ release_lib/
         ├─ __init__.py
         ├─ cli.py
         ├─ description_guard.py
         ├─ errors.py
         ├─ github_release.py
         ├─ package_check.py
         ├─ readme_check.py
         └─ release_publish.py
```

技能包只包含 `mod-auto-release/` 下的 13 个源码文件，不含测试、日志、缓存或本机路径配置。

技能入口要求使用目标 mod 已有的本地 Git 仓库：按 `origin` 地址定位，修改前检查并快进，存在本地改动或分叉时保留并报告；description 与 README 直接在该仓库修改，通过检查后正常提交并推送。已有本地仓库时不得另建克隆或整仓下载，也不得用 GitHub API 绕过本地仓库。发布新版本时，新标签在本地仓库创建并推送；Release 的草稿、上传、核对、发布与回读通过 `gh` 执行。

## 依赖与适用环境

- Windows；本机 Python 3.10 及以上（本机为 3.14.7）。
- 只使用 Python 标准库。
- 在线核对、打包上传与发布额外使用本机 `gh`（本机 2.97.0）并已登录可访问目标仓库。在线核对通过 `gh release download --output -` 下载到内存；发布通过 GitHub API 创建草稿、向 `uploads.github.com` 上传 zip、下载核对、发布与删除草稿。
- 不依赖网络或游戏进程的其他命令只读本地文件。

## 命令行

入口：`python scripts/release.py`。

| 命令 | 作用 | 退出码 |
|---|---|---|
| `--version` | 输出 `mod-auto-release 0.3.0-dev` | 0 |
| `description snapshot --mod-root <目录> [--state <文件>]` | 保存 description 全目录快照；默认位于系统临时目录 `mod-auto-release/` | 0 成功；2 无法保存或状态路径非法 |
| `description check --mod-root <目录> [--state <文件>]` | 对照快照检查数字/非数字改动与 20 字节上限 | 0 通过；1 违规；2 快照缺失或无法检查 |
| `readme check --mod-root <目录>` | 检查双语 README 的文件、顶部互链、四个固定标题和许可证章节 | 0 通过（可有警告）；1 结构不通过；2 目录不存在 |
| `release check --installed-mod <目录> --zip-file <zip>` | 离线核对本地 zip | 0 通过；1 不通过；2 文件/目录缺失 |
| `release check --installed-mod <目录> [--mod-root <目录>] [--repo owner/name] [--tag <tag>] [--asset <名>]` | 通过 `gh` 读取并核对 GitHub Release 资产 | 0 通过；1 不通过；2 选资产/gh/网络失败 |
| `release package --installed-mod <目录> --output <新 zip>` | 从已安装目录生成不覆盖、排除 `.pdb` 的正确布局 zip | 0 成功；2 输出已存在或无法生成 |
| `release publish --mod-root <目录> --installed-mod <目录> [--tag <名>] [--title <标题>] [--notes <正文> 或 --notes-file <文件>] [--asset-name <名>]` | 新建标签与草稿 Release，上传并核对后发布和回读 | 0 成功；1 草稿或发布后核对失败；2 参数、同步、标签、网络或 gh 失败 |

所有路径参数接受绝对路径或当前目录下的相对路径。`release check` 的 `--mod-root` 只用于从 `git remote origin` 推断 GitHub 仓库；也可以显式传 `--repo`。`release publish` 必须同时提供 `--mod-root` 与 `--installed-mod`。

## 检查规则摘要

- **description**：遍历 `description/` 全部文件。只允许现有 `.md` 删除 ASCII 数字后的骨架不变，并把数字序列差异控制在每文件 20 字节以内；非 `.md` 文件、增删文件、文字/标点/空白变化均失败。脚本不判断改的是不是「当前支持版本」，该语义由 Agent 判断。
- **README**：`README.md` 与 `README.en.md` 均需存在；切换链接需在第一个二级标题前且位于前 20 行；中文必需标题为「仓库结构」「构建与所需环境」「安装与使用」「许可证」，英文对应为 `Repository Structure`、`Build and Requirements`、`Installation and Usage`、`License`；许可证章节需含 `MITNC`、`1.0` 与 MITNC 链接。围栏代码里的标题和链接不算。固定四类以外的可疑标题（更新日志、限制、测试声明、版本信息等）给出警告但不改变退出码。
- **发布包**：基准是已安装目录下除顶层 `.sts2-workshop-uploader/` 与任意位置 `.pdb` 外的全部普通文件。zip 必须只有一个顶层目录且名称等于安装文件夹名；条目路径安全；文件集合与内容逐字节一致。zip 内含 `.pdb` 按多余文件失败。不合格时列出缺少、多余、内容不一致和布局问题。
- **打包**：按相对路径排序写入 `<安装文件夹名>/<相对路径>`，跳过 `.pdb` 并报告数量；写入临时文件、自检通过后再改名为输出；拒绝覆盖已存在输出，不修改已安装目录。
- **新版本发布**：从已安装顶层清单读取 `id`、`name`、`version`；默认标签 `v<版本>`、标题 `<清单名称> <版本>`、资产名 `<安装文件夹>.<标签>.zip`。本地当前分支必须与远端同名分支同提交；本地或远端标签已存在则失败。先创建并推送新标签、创建草稿 Release 并上传运行包，再下载草稿资产核对大小、SHA-256、布局、集合与内容；通过后才发布并再次下载回读。

## 失败处理与边界

- `release check` 与 `release package` 不写远端，不创建、删除或替换 Release。只有显式运行 `release publish` 才会写 Release。
- 发布前核对失败时删除本次新标签与草稿 Release；发布后回读失败时保留已公开 Release 并向用户报告。发布流程不改动旧 Release 的资产或旧标签。
- 工具只报告与已安装副本的一致性，不启动游戏、不构建 mod、不代表运行验证。
- README 重写直接覆盖，不生成备份。description 快照与发布临时 zip 由系统临时目录或 `TemporaryDirectory` 管理。

## 测试

测试位于 `8.TEST/0.3.0-dev/`，共 75 项：

```powershell
python -B 8.TEST/0.3.0-dev/test_description_guard.py -v
python -B 8.TEST/0.3.0-dev/test_readme_check.py -v
python -B 8.TEST/0.3.0-dev/test_release_package.py -v
python -B 8.TEST/0.3.0-dev/test_release_publish.py -v
python -B 8.TEST/0.3.0-dev/test_skill_rules.py -v
```

测试日志在工作目录的 `8.TEST/0.3.0-dev/logs/`（被 `.gitignore` 排除）。`test_skill_rules.py` 会检查双安装目录与候选包，必须在同步安装和打包之后运行。旧版测试保留在 `8.TEST/0.2.0-dev/` 与 `8.TEST/0.1.0-dev/`。

## 安装与打包

```powershell
powershell -NoProfile -File TOOLS/scripts/sync-skill.ps1
powershell -NoProfile -File TOOLS/scripts/sync-skill.ps1 -ZipOutputPath "C:\...\ModAutoRelease\10.OUTPUT\mod-auto-release-0.3.0-dev-r1.zip"
```

脚本会清理安装目录中源码已不存在的多余文件（进入回收站），并用 SHA-256 校验安装目录与压缩包。已存在的 zip 路径会被拒绝。
