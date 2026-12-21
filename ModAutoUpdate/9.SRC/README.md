# 源码说明

本目录用于保存 AutoUpdate 可安装技能的源码。当前只有设计文档，尚无运行代码。

## 计划布局

```text
sts2-mod-autoupdate/
  SKILL.md
  references/
  scripts/
    sts2mod/
  assets/
    dependencies.json
```

源码的入口是 `SKILL.md` 与 `scripts/sts2mod/cli.py`。工具包按 [6.SPEC/004-命令行与报告契约.md](../6.SPEC/004-命令行与报告契约.md) 与 [005-技能包与维护契约.md](../6.SPEC/005-技能包与维护契约.md) 实现。

构建后的可分发包写入 `10.OUTPUT/`，本目录不存放运行期临时文件。

## 当前状态

- 版本：0.1.0 设计基线
- 可执行文件：无
- 实现计划：[2.PLANS/001-G-AutoUpdate首版建设.md](../2.PLANS/001-G-AutoUpdate首版建设.md)
