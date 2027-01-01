# README 以描述文件为底稿并固定四类补充章节

| 项目 | 内容 |
|---|---|
| 状态 | 已接受 |
| 日期 | 2027-01-01 |
| 项目版本 | 0.1.0-dev |
| 相关文件 | [SKILL.md](../9.SRC/mod-auto-release/SKILL.md)、[README规则.md](../9.SRC/mod-auto-release/references/README规则.md)、[readme_check.py](../9.SRC/mod-auto-release/scripts/release_lib/readme_check.py) |

## 背景

description 是 Steam 创意工坊文案，README 面向 GitHub。用户要求 README 根据 description 内容修改，并补仓库结构、构建与环境、安装使用、许可证；中文默认 `README.md`，英文 `README.en.md`，顶部可互相切换。现有 mod 的 README 普遍包含版本表、更新日志、限制与测试说明等额外内容，不符合用户对 README 的新要求。固定章节名便于脚本做结构检查，也能避免模型自由发挥。

## 决策

README 以对应语言的最新 description 为唯一介绍内容来源，再增加四个固定二级标题：中文「仓库结构」「构建与所需环境」「安装与使用」「许可证」，英文「Repository Structure」「Build and Requirements」「Installation and Usage」「License」。旧 README 中 description 之外的附加段落不保留。许可证章节必须出现 MITNC 链接。脚本检查文件存在、顶部切换链接和章节结构；内容是否越界由技能规则与汇报约束。

## 备选方案

- 保留旧 README 再追加内容：否决，会把版本表、更新日志、测试声明等继续留在 README。
- 章节名自由发挥：否决，无法稳定检查，也容易增加用户不要的章节。
- 脚本自动从 description 拼出 README：否决，仓库结构和构建方法需要阅读源码、脚本与工程文件，而且需要 `README.en.md` 的英文质量。

## 后果

- 真实 mod 首次使用该技能时，原有 README 可能大幅缩短或删除旧章节，这是按新规则重写的结果。
- 构建命令、仓库结构和依赖必须从目标仓库核实；找不到时报告，不能编造。
- 英文缺失时创建；中文缺失时同样按中文 description 创建。
