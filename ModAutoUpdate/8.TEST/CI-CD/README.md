# 本地 pre-commit 门禁

本目录保存长期有效的本地门禁工具。门禁在 `git commit` 前自动检查暂存内容，不配置 GitHub Actions、Jenkins 等云端 CI。决策背景见 [ADR-016](../../4.ADR/016-门禁采用本地pre-commit与两档检查.md)，本轮实施记录见 [计划 013-S](../../2.PLANS/013-S-建立本地pre-commit两档门禁.md)。

## 启用方式

本机仓库已经设置。重新检出仓库后，在仓库根目录执行：

```powershell
git config core.hooksPath ModAutoUpdate/8.TEST/CI-CD
git config --get core.hooksPath
```

第二条命令应输出 `ModAutoUpdate/8.TEST/CI-CD`。这条设置只写入本机 `.git/config`，不随仓库提交。门禁入口是已跟踪的 [pre-commit](pre-commit)，它调用同目录的 [gate.py](gate.py)。不需要把脚本复制到 `.git/hooks`。根目录 `.gitattributes` 把入口固定为 LF，避免 Windows 检出时把 shebang 行改成 CRLF。

## 两档流程

门禁读取 `git diff --cached` 的暂存路径，自动选择流程：

| 模式 | 触发条件 | 检查内容 |
|---|---|---|
| 快速模式 | 全部暂存路径都以 `.md`、`.markdown`、`.txt` 或 `.rst` 结尾 | 暂存差异空白、隐私、Markdown 相对链接 |
| 全套模式 | 任一暂存路径不属于上述文档类型 | 快速模式全部检查，另加 Python、JSON、PowerShell 语法与基本格式检查，以及 AutoUpdate 命令行版本冒烟 |

没有暂存改动时，门禁直接跳过。检查命令本身使用 `git checkout-index` 把索引导出到临时目录，所有链接和语法检查都针对该暂存快照。工作区里未暂存的修改不会影响本次检查结果。

### 快速模式

- **暂存差异空白**：执行 `git diff --cached --check --no-renames`，拒绝新增行尾随空格等问题。
- **隐私检查**：阻断 `.env`、`.env.*`、`PRIVACY/`、证书与密钥文件、工具工作痕迹和规则禁止上传的转储路径；扫描新增或修改行的具体本机用户目录、常见令牌、私钥标记、口令赋值和带凭据的 URL。报错只列文件名、行号和类型，不回显命中的敏感值，占位路径 `C:/Users/you/` 等不误报。
- **Markdown 相对链接**：检查全部已暂存的 Markdown 文件，解析相对文件、目录、图片和页面内锚点之前的目标路径。外部 URL、纯锚点、围栏代码块和行内代码不参与链接检查。

### 全套模式

- **代码配置 lint**：使用 Python 标准库检查全部已暂存 Python 文件的语法、UTF-8、缩进制表符、行尾空白和末尾换行；解析全部 JSON；调用本机 `pwsh` 或 `powershell` 解析全部 `.ps1`。
- **命令行冒烟**：在暂存快照中执行 `python -B ModAutoUpdate/9.SRC/mod-auto-update/scripts/autoupdate.py --version`，要求退出码为 0。该检查覆盖入口导入与版本输出，不联网，不改文件。

本机没有安装 Ruff、Flake8 或 Pylint。本轮不下载第三方工具，使用上述零依赖 lint。以后需要更完整的静态分析时，应先向用户说明工具、来源和版本，再取得安装许可。

全套模式不重跑 `8.TEST/0.4.0-dev/` 下现有的 57 项版本验收测试。那套测试涉及真实参考快照、本机安装副本和较长的运行时间，仍用于版本改动后的完整回归与最终验证。门禁只保留每次提交都需要的基础检查。

## 失败处理

门禁失败时，提交不会生成。按输出中的文件名、行号和检查项修复，重新 `git add`，再执行 `git commit`。不得使用 `git commit --no-verify` 绕过门禁，也不得使用 `git add -f` 把已忽略的机密或测试数据强行加入暂存区。

隐私检查只约束本次新增或修改的行与新增路径。仓库历史文档中已有的本机路径不会因本次门禁启用而自动清理，也不应在无关改动中顺手改写。

## 自测

在仓库根目录运行：

```powershell
python -B ModAutoUpdate/8.TEST/0.4.0-dev/test_local_gate.py -v
```

失败方式与验收基准见 [TEST_CASES-04.md](../0.4.0-dev/TEST_CASES-04.md)。测试使用临时 Git 仓库，不会修改本仓库历史。完整运行日志保存在已忽略的 `8.TEST/0.4.0-dev/logs/`。
