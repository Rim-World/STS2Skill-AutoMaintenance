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
   │  └─ 发布包核对与修复.md
   └─ scripts/
      ├─ release.py
      └─ release_lib/
         ├─ __init__.py
         ├─ cli.py
         ├─ description_guard.py
         ├─ errors.py
         ├─ github_release.py
         ├─ package_check.py
         └─ readme_check.py
```

技能包只包含 `mod-auto-release/` 下的 12 个源码文件，不含测试、日志、缓存或本机路径配置。

技能入口要求使用目标 mod 已有的本地 Git 仓库：按 `origin` 地址定位，修改前检查并快进，存在本地改动或分叉时保留并报告；description 与 README 直接在该仓库修改，通过检查后正常提交并推送。已有本地仓库时不得另建克隆或整仓下载，也不得用 GitHub API 绕过本地仓库；GitHub Release 资产仍由 `gh` 核对或替换。

## 依赖与适用环境

- Windows；本机 Python 3.10 及以上（本机为 3.14.7）。
- 只使用 Python 标准库。
- 在线发布包核对额外使用本机 `gh`（本机 2.97.0）并已登录可访问目标仓库；下载通过 `gh release download --output -` 进入内存，不在项目或游戏目录生成临时 zip。发布流程中已授权的同名资产替换由 Agent 调用 `gh release upload --clobber`。
- 不依赖网络或游戏进程的其它命令只读本地文件。

## 命令行

入口：`python scripts/release.py`。

| 命令 | 作用 | 退出码 |
|---|---|---|
| `--version` | 输出 `mod-auto-release 0.2.0-dev` | 0 |
| `description snapshot --mod-root <目录> [--state <文件>]` | 保存 description 全目录快照；默认位于系统临时目录 `mod-auto-release/` | 0 成功；2 无法保存或状态路径非法 |
| `description check --mod-root <目录> [--state <文件>]` | 对照快照检查数字/非数字改动与 20 字节上限 | 0 通过；1 违规；2 快照缺失或无法检查 |
| `readme check --mod-root <目录>` | 检查双语 README 的文件、顶部互链、四个固定标题和许可证章节 | 0 通过（可有警告）；1 结构不通过；2 目录不存在 |
| `release check --installed-mod <目录> --zip-file <zip>` | 离线核对本地 zip | 0 通过；1 不通过；2 文件/目录缺失 |
| `release check --installed-mod <目录> [--mod-root <目录>] [--repo owner/name] [--tag <tag>] [--asset <名>]` | 通过 `gh` 读取并核对 GitHub Release 资产 | 0 通过；1 不通过；2 选资产/gh/网络失败 |
| `release package --installed-mod <目录> --output <新 zip>` | 从已安装目录生成正确布局 zip；不覆盖已有输出 | 0 成功；2 输出已存在或无法生成 |

所有路径参数接受绝对路径或当前目录下的相对路径。`--mod-root` 在 `release check` 中仅用于从 `git remote origin` 推断 GitHub 仓库；也可以显式传 `--repo`。

## 检查规则摘要

- **description**：遍历 `description/` 全部文件。只允许现有 `.md` 删除 ASCII 数字后的骨架不变，并把数字序列差异控制在每文件 20 字节以内；非 `.md` 文件、增删文件、文字/标点/空白变化均失败。脚本不判断改的是不是「当前支持版本」，该语义由 Agent 判断。
- **README**：`README.md` 与 `README.en.md` 均需存在；切换链接需在第一个二级标题前且位于前 20 行；中文必需标题为「仓库结构」「构建与所需环境」「安装与使用」「许可证」，英文对应为 `Repository Structure`、`Build and Requirements`、`Installation and Usage`、`License`；许可证章节需含 `MITNC`、`1.0` 与 MITNC 链接。围栏代码里的标题和链接不算。固定四类以外的可疑标题（更新日志、限制、测试声明、版本信息等）给出警告但不改变退出码。
- **发布包**：基准是已安装目录下除顶层 `.sts2-workshop-uploader/` 外的全部普通文件。zip 必须只有一个顶层目录且名称等于安装文件夹名；条目路径安全；文件集合与内容逐字节一致。不合格时列出缺少、多余、内容不一致和布局问题。
- **打包**：按相对路径排序写入 `<安装文件夹名>/<相对路径>`；写入临时文件、自检通过后再改名为输出；拒绝覆盖已存在输出。不会修改已安装目录。

## 失败处理与边界

- CLI 工具不自动回滚 description，不执行远端上传、替换或删除。用户显式调用发布流程时，Agent 按技能参考自动替换本次选定的同名运行资产；只要求核对时不替换。
- 工具只报告与已安装副本的一致性，不启动游戏、不构建 mod、不代表运行验证。
- `release package` 只生成新 zip 并拒绝覆盖本地已有输出；同名资产替换、tag 与资产范围限制见技能参考文件。README 重写直接覆盖，不生成备份。

## 测试

测试位于 `8.TEST/0.2.0-dev/`，共 66 项：

```powershell
python -B 8.TEST/0.2.0-dev/test_description_guard.py -v
python -B 8.TEST/0.2.0-dev/test_readme_check.py -v
python -B 8.TEST/0.2.0-dev/test_release_package.py -v
python -B 8.TEST/0.2.0-dev/test_skill_rules.py -v
```

测试日志在工作目录的 `8.TEST/0.2.0-dev/logs/`（被 `.gitignore` 排除）。`test_skill_rules.py` 会检查双安装目录与候选包，必须在同步安装和打包之后运行。旧版测试保留在 `8.TEST/0.1.0-dev/`。

## 安装与打包

```powershell
powershell -NoProfile -File TOOLS/scripts/sync-skill.ps1
powershell -NoProfile -File TOOLS/scripts/sync-skill.ps1 -ZipOutputPath "C:\...\ModAutoRelease\10.OUTPUT\mod-auto-release-0.2.0-dev-r3.zip"
```

脚本会清理安装目录中源码已不存在的多余文件（进入回收站），并用 SHA-256 校验安装目录与压缩包。已存在的 zip 路径会被拒绝。
