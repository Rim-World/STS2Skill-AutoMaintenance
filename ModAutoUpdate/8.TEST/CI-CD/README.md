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
| 快速模式 | 全部暂存路径都以 `.md`、`.markdown`、`.txt` 或 `.rst` 结尾 | 暂存差异空白、隐私（新增行与暂存快照全量文本/压缩包成员）、Markdown 相对链接 |
| 全套模式 | 任一暂存路径不属于上述文档类型 | 快速模式全部检查，另加 Pylint Python 静态检查、JSON 与 PowerShell 语法检查，以及 AutoUpdate 命令行版本冒烟 |

没有暂存改动时，门禁直接跳过。检查命令本身使用 `git checkout-index` 把索引导出到临时目录，所有链接和语法检查都针对该暂存快照。工作区里未暂存的修改不会影响本次检查结果。

### 快速模式

- **暂存差异空白**：执行 `git diff --cached --check --no-renames`，拒绝新增行尾随空格等问题。
- **隐私检查**：阻断 `.env`、`.env.*`、`PRIVACY/`、证书与密钥文件、工具工作痕迹和规则禁止上传的转储路径；扫描新增或修改行的具体本机用户目录、常见令牌、私钥标记、口令赋值和带凭据的 URL。2027-01-02 起还对暂存快照的全部普通文件做全量文本扫描，并读取 `.zip` 成员内容做同样扫描；损坏、无法读取或超过 20 MB 的压缩包按失败处理。报错只列文件名、成员名、行号和类型，不回显命中的敏感值，占位路径 `C:/Users/you/`、`C:/Users/<user>/` 与 `%USERPROFILE%` 不误报。
- **Markdown 相对链接**：检查全部已暂存的 Markdown 文件，解析相对文件、目录、图片和页面内锚点之前的目标路径。外部 URL、纯锚点、围栏代码块和行内代码不参与链接检查。

### 全套模式

- **Python 静态检查**：对暂存快照中的全部 `.py` 文件运行本机 `pylint 4.2.1`，读取暂存快照内的项目配置 `.pylintrc`。当前启用错误、警告、行尾空白（`C0303`）和末尾换行（`C0304`）；缺少配置、Pylint 未安装、调用超时或诊断输出异常都会阻断提交。Pylint 诊断直接列出相对路径、行号、消息编号、原文与规则名；失败时修正代码，不添加局部忽略。
- **其他配置检查**：解析全部 JSON 必须为合法 UTF-8 JSON；调用本机 `pwsh` 或 `powershell` 解析全部 `.ps1`。
- **命令行冒烟**：在暂存快照中执行 `python -B ModAutoUpdate/9.SRC/mod-auto-update/scripts/autoupdate.py --version`，要求退出码为 0。该检查覆盖入口导入与版本输出，不联网，不改文件。

本机已在当前 Python 3.14.7 虚拟环境安装 `pylint 4.2.1`，来源为 PyPI。依赖版本固定在 [requirements.txt](requirements.txt)，需要重装时在当前 Python 环境运行：

```powershell
python -m pip install -r ModAutoUpdate/8.TEST/CI-CD/requirements.txt
```

门禁不会自动安装工具。`.pylintrc` 放在仓库根目录，只启用错误、警告和两项基础格式检查；缺少文档字符串、命名、函数拆分等纯风格规则不纳入当前基线。2027-01-01 的基线记录见 [Pylint 替换核验](../../3.DOCS/018-T-门禁Pylint替换核验.md)。

全套模式不重跑 `8.TEST/0.4.0-dev/` 下现有的 57 项版本验收测试。那套测试涉及真实参考快照、本机安装副本和较长的运行时间，仍用于版本改动后的完整回归与最终验证。门禁只保留每次提交都需要的基础检查。

## 失败处理

门禁失败时，提交不会生成。按输出中的文件名、行号和检查项修复，重新 `git add`，再执行 `git commit`。不得使用 `git commit --no-verify` 绕过门禁，也不得使用 `git add -f` 把已忽略的机密或测试数据强行加入暂存区。

隐私检查读取暂存快照，不读取未暂存工作区，也不会自动清理历史。全量扫描发现既有内容时会阻止本次提交，需要按用户授权修复后重新暂存；门禁不改写 Git 历史，也不删除文件。未跟踪文件、日志、托管平台缓存和旧远端对象不在扫描范围。

## 自测

在仓库根目录运行：

```powershell
python -B ModAutoUpdate/8.TEST/0.4.0-dev/test_local_gate.py -v
```

失败方式与验收基准见 [TEST_CASES-04.md](../0.4.0-dev/TEST_CASES-04.md)，Pylint 接入的失败方式见 [TEST_CASES-10.md](../0.4.0-dev/TEST_CASES-10.md)，全量隐私检查的失败方式见 [TEST_CASES-11.md](../0.4.0-dev/TEST_CASES-11.md)。测试现为 26 项，使用临时 Git 仓库，不会修改本仓库历史。完整运行日志保存在已忽略的 `8.TEST/0.4.0-dev/logs/`。
