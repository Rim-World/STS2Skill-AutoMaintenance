# README 规则

README 面向 GitHub 读者，description 面向 Steam 创意工坊。README 的介绍内容以更新后的对应语言 description 为唯一底稿，再补充仓库开发与安装信息。

## 修改入口

目标 mod 已有本地仓库时，必须在该仓库根目录直接读取并覆盖 README，不得复制到另一个目录，也不得另建克隆。写完后按技能入口的「同步已有本地仓库」规则，通过该已有本地仓库提交并推送本次允许修改的文件。

## 文件与语言切换

- 中文为默认语言，文件名 `README.md`。
- 英文文件名 `README.en.md`；不存在时必须创建。
- 两个文件都要在顶部放语言切换链接，位置在第一个二级标题之前且位于前 20 行内。推荐写法：

  ```markdown
  # 标题

  [English](README.en.md) | 简体中文
  ```

  ```markdown
  # Title

  English | [简体中文](README.md)
  ```

## 必需的四个二级标题

中文 README 必须使用以下二级标题（文字必须一致）：

- `## 仓库结构`
- `## 构建与所需环境`
- `## 安装与使用`
- `## 许可证`

英文 README 必须使用以下二级标题（文字必须一致）：

- `## Repository Structure`
- `## Build and Requirements`
- `## Installation and Usage`
- `## License`

标题之外的介绍内容按对应语言 description 组织。可以把 description 的小节改成 README 的层级，也可以修正语句衔接，但不得改变事实。

重写 README 时直接覆盖现有 `README.md` 与 `README.en.md`，不生成备份文件或其他旧版副本。被删除的旧内容从目标仓库的 git 历史查看。

## 四类补充内容

### 仓库结构

根据目标仓库实际顶层目录与关键文件写，不能照抄其他 mod 的目录。至少说明源码、产物、描述文件、许可证和本文档的位置。不要列出不存在的目录。

### 构建与所需环境

根据目标仓库的 `.csproj`、构建脚本、README、用户上级 `AGENTS.md` 与实际工程配置写。说明需要的 .NET SDK、Godot 版本（如果工程导出 PCK）、构建入口和命令。不要编造脚本名、路径或版本；找不到可靠信息时向用户报告，不要自行补全。

### 安装与使用

根据 description 的使用说明、manifest 依赖和实际发布包布局写。说明解压到游戏的 `mods` 文件夹后应形成的顶层文件夹，以及依赖 mod 的安装方式。不要把与本 mod 无关的操作写进去。

### 许可证

只写 MITNC 1.0 及其说明，包含 `MITNC`、`1.0` 和链接 `https://github.com/the-shop/mitnc`，并指向仓库的 `LICENSE`。例如：

```markdown
## 许可证

本项目采用 [MITNC 1.0](https://github.com/the-shop/mitnc) 许可，许可证全文见 [LICENSE](LICENSE)。
```

```markdown
## License

This project is licensed under [MITNC 1.0](https://github.com/the-shop/mitnc). See [LICENSE](LICENSE) for the full license text.
```

## 不得加入的内容

不得在 README 中擅自加入以下内容，也不得保留旧 README 中 description 没有的同类内容：

- 防御性写作、免责声明、额外限制；
- 测试声明、测试结果、未测试说明；
- description 没有的额外版本信息、版本表、兼容性承诺；
- 更新日志、版本历史、变更记录；
- 其他 description 没有的产品声明、承诺或限制。

description 本身已有的说明（包括限制、兼容性或测试说明）可以随 description 保留；不得在此之外新增。旧 README 中的版本表、更新日志、额外文档索引、额外限制或测试说明如果没有对应 description 内容，应删除。

## 检查

写完后运行：

```powershell
python scripts/release.py readme check --mod-root "<目标 mod 仓库>"
```

脚本检查文件存在、顶部切换链接、四个固定二级标题和许可证章节。它不判断语义是否超出 description；出现警告时人工确认没有新增禁止内容。退出码非 0 时只修改 README 后重跑。
