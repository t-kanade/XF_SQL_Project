# AGENTS.md

本文件面向 AI coding agents，用来快速了解当前项目。项目根目录下未发现已有 `AGENTS.md`，因此本文件根据当前代码、`README.md` 和命令行行为整理。

## 项目概览

这是一个批量 Word 转 Markdown 工具，主要处理 `docFile/` 目录下的 `.doc` 文件，并把每个源文件转换成 `output/<原文件名>/` 下的一组输出文件：

- `<原文件名>.docx`：由 LibreOffice 从 legacy `.doc` 转换得到，或从输入 `.docx` 复制得到。
- `<原文件名>.md`：解析 DOCX 包内 XML 后生成的 Markdown。
- `pic/`：从 DOCX 的 `word/media/` 提取出的图片资源。

项目当前不是一个打包后的 Python package，也没有 Web 服务、前端应用、数据库或常驻进程。它是一个本地命令行转换脚本。

## 技术栈和配置文件

- 语言：Python 3。
- 当前环境检查到的 Python：`Python 3.9.6`。
- 外部运行时依赖：LibreOffice 的 `soffice` 或 `libreoffice` 命令，用于 `.doc -> .docx`。
- Python 依赖：代码只使用 Python 标准库，没有第三方 Python 包。
- 项目根目录未发现 `pyproject.toml`、`setup.py`、`requirements.txt`、`package.json`、`Cargo.toml`、`Makefile`、`Dockerfile`、`docker-compose.yml` 或 `.github/` 配置。
- 当前机器检查到 `soffice` 路径：`/usr/local/bin/soffice`。

LibreOffice 自动查找逻辑在 `scripts/word_to_markdown_lib/soffice.py`：

- 先查找 PATH 中的 `soffice`、`libreoffice`。
- macOS 还会检查 `/Applications/LibreOffice.app/Contents/MacOS/soffice` 和用户 Applications 目录。
- Windows 会检查 Program Files 下的 LibreOffice。
- Linux/Unix 会检查 `/usr/bin/soffice`、`/usr/local/bin/soffice`、`/snap/bin/libreoffice`。

## 目录结构

```text
README.md                              # 中文使用说明和代码结构说明
docFile/                               # 默认输入目录，当前放置 .doc 源文件
output/                                # 默认输出目录，每个文档一个同名子目录
scripts/word_to_markdown.py            # 命令行入口
scripts/word_to_markdown_lib/          # 转换逻辑模块
tmp/                                   # 临时/辅助资料与下载内容
```

当前 `docFile/` 中有 `.doc` 示例源文件，例如：

- `101常州工学院新北校区.doc`
- `203薛家爱心护理院.doc`
- `204方圆制药.doc`
- `226常州光阳摩托车有限公司.doc`

当前 `output/` 中已有这些文档的转换结果。`tmp/` 下包含临时文档、LibreOffice 安装包、pandoc 压缩包和 antiword 工具源码/产物；主转换代码不从 `tmp/` 入口启动。

## 运行方式

在项目根目录运行默认批量转换：

```bash
python3 scripts/word_to_markdown.py
```

默认行为：

- 扫描 `docFile/`。
- 默认只处理 `.doc` 文件。
- 输出到 `output/`。
- 每个文档创建 `output/<原文件名>/`。

指定输入和输出目录：

```bash
python3 scripts/word_to_markdown.py --input-dir docFile --output-root output
```

转换单个文件：

```bash
python3 scripts/word_to_markdown.py "docFile/input.doc"
```

批量扫描时同时包含 `.docx`：

```bash
python3 scripts/word_to_markdown.py --include-docx
```

查看 CLI 参数：

```bash
python3 scripts/word_to_markdown.py --help
```

## 构建和部署

当前项目没有单独构建步骤，也没有部署配置。修改 Python 源码后可以直接运行 `python3 scripts/word_to_markdown.py ...` 验证。

如果要在新机器上使用，需要确保：

- 安装 Python 3。
- 安装 LibreOffice。
- `soffice` 或 `libreoffice` 可以在 PATH 中找到，或位于代码已覆盖的系统默认路径。

## 运行时架构

主要调用链如下：

1. `scripts/word_to_markdown.py`
   - 只负责导入 `word_to_markdown_lib.cli.run_main()` 并作为命令行入口退出。
2. `word_to_markdown_lib/cli.py`
   - 解析参数。
   - 将相对路径按项目根目录解析。
   - 根据是否传入单个文件，调用批量转换或单文件转换。
   - 捕获 `RuntimeError`，以 `[word_to_markdown] error: ...` 输出到 stderr 并返回 1。
3. `word_to_markdown_lib/batch.py`
   - `discover_word_files()` 扫描输入目录，默认只包含 `.doc`，并跳过 Word 临时文件 `~$...`。
   - `convert_word_file()` 为每个输入创建输出目录。
   - `.doc` 先走 LibreOffice 转 `.docx`。
   - `.docx` 会先校验，再复制到输出目录。
   - 调用 `DocxMarkdownConverter` 生成 Markdown 和图片目录。
4. `word_to_markdown_lib/soffice.py`
   - 查找 LibreOffice。
   - 使用 `subprocess.run()` 调用 headless LibreOffice。
   - 使用临时 LibreOffice profile：`-env:UserInstallation=file://<tempdir>`。
5. `word_to_markdown_lib/docx_package.py`
   - 校验 DOCX 是否是合法 zip 包。
   - 检查是否存在 `word/document.xml`。
   - 解析 WordprocessingML XML。
   - 解析 relationships 并解析 part 路径。
6. `word_to_markdown_lib/converter.py`
   - 读取 DOCX zip。
   - 提取 `word/media/` 下的图片到 `pic/`。
   - 读取 `word/document.xml` 和可选的 `word/numbering.xml`。
   - 将段落、标题、列表、超链接、图片、表格转为 Markdown/HTML。
   - 表格输出为 HTML `<table>`，以保留 `rowspan` 和 `colspan`。
7. `word_to_markdown_lib/formatting.py`
   - 处理空白字符归一化。
   - 转义 Markdown 和 HTML。
   - 合并相邻 Markdown 加粗片段。
   - 折叠多余空行。

## 代码组织和模块职责

- `common.py`
  - `log()` 统一输出 `[word_to_markdown] ...` 日志。
  - `run()` 封装 `subprocess.run(..., text=True, capture_output=True, check=False)`。

- `cli.py`
  - 命令行参数和路径解析。
  - 注意 `repo_root = Path(__file__).resolve().parents[2]`，因此默认路径以项目根为基准。

- `batch.py`
  - 输入文件发现、输出目录创建、单文件调度。
  - `ConversionResult` 是 dataclass，记录 source、output_dir、markdown、docx、image_count。

- `soffice.py`
  - LibreOffice 查找和 `.doc -> .docx` 转换。
  - 转换后调用 `validate_docx()` 确认结果不是损坏 DOCX 或嵌入 legacy binary 的异常文件。

- `docx_package.py`
  - Word DOCX 包结构相关常量和工具函数。
  - 定义 XML namespace、relationship 模型、路径解析、DOCX 校验。

- `converter.py`
  - 核心 DOCX 到 Markdown 转换器。
  - 直接使用 `zipfile` 和 `xml.etree.ElementTree` 解析 DOCX。
  - 支持段落、标题样式、编号/项目符号、run 内加粗/斜体/下划线、超链接、Drawing/VML 图片、表格和嵌套表格。
  - 表格单元格内容用 `<br>` 连接，复杂合并单元格用 HTML 属性保留。

- `formatting.py`
  - 文本转义和 Markdown 后处理。

## 开发约定

- 主要文档和 README 使用中文；面向项目的说明也应优先使用中文。
- Python 文件统一使用 `from __future__ import annotations`。
- 代码风格偏向标准库实现：`pathlib.Path`、`dataclasses.dataclass`、类型注解、显式 `RuntimeError`。
- 不要引入第三方依赖，除非确实需要并同步补充依赖管理文件；当前项目没有依赖管理文件。
- 保持命令行入口薄，转换逻辑放在 `scripts/word_to_markdown_lib/` 模块内。
- 错误应通过 `RuntimeError` 传递给 `run_main()`，让 CLI 输出统一错误格式。
- 调用外部命令时沿用 list 参数形式，不要拼接 shell 字符串。
- 输出目录结构是项目行为的一部分：每个输入文档对应 `output/<stem>/<stem>.docx`、`output/<stem>/<stem>.md`、`output/<stem>/pic/`。
- Markdown 中的图片引用使用相对路径 `pic/<文件名>`。
- Word 表格不要强行转 Markdown 管道表；现有策略是输出 HTML `<table>` 以保留合并单元格。

## 测试和验证

当前项目没有自动化测试目录或测试框架配置。修改后建议至少执行以下验证：

```bash
python3 scripts/word_to_markdown.py --help
```

如果 LibreOffice 可用，并且可以覆盖或更新 `output/` 中的转换结果，再运行：

```bash
python3 scripts/word_to_markdown.py
```

或对单个文档做较小范围验证：

```bash
python3 scripts/word_to_markdown.py "docFile/101常州工学院新北校区.doc"
```

人工检查重点：

- 命令是否返回 0。
- 输出 Markdown 是否存在且为 UTF-8 文本。
- 图片是否提取到 `pic/`，Markdown 图片链接是否能对应到实际文件。
- 复杂表格是否仍以 HTML `<table>` 输出，并保留 `rowspan` / `colspan`。
- 标题、编号列表、加粗/斜体/下划线、超链接是否没有明显损坏。

也可以用 Python 标准库做语法检查：

```bash
python3 -m compileall scripts
```

注意：`compileall` 会生成 `__pycache__/`，如果不希望留下缓存文件，验证后需要清理。

## 安全和数据注意事项

- 该工具会处理 Word 文档。对不可信 `.doc` 文件运行 LibreOffice 转换前，应理解这会启动外部程序解析复杂文档格式。
- 代码当前不使用 `shell=True`，外部命令参数以 list 形式传给 `subprocess.run()`。
- `DocxMarkdownConverter.convert()` 会在转换前删除并重建当前输出文档目录下的 `pic/` 文件夹；不要把手工维护的文件放在该 `pic/` 下。
- 运行转换会更新 `output/` 下的 `.docx`、`.md` 和图片文件。改代码时注意不要误把生成产物当成源码逻辑修改。
- DOCX 解析基于 zip 和 XML。`validate_docx()` 会检查 `word/document.xml` 是否存在、XML 是否可解析、body 是否存在，并拦截一种疑似嵌入 legacy `.doc` binary 的异常转换结果。
- 超链接目标会按 DOCX relationships 中的 target 写入 Markdown 或 HTML；当前代码不做 URL 安全过滤。

## 已知限制

- 没有自动化测试覆盖。
- 没有 lint/format 配置。
- 没有持续集成或部署流程。
- 默认批量模式只扫描输入目录第一层文件，不递归子目录。
- 默认批量模式不处理 `.docx`，除非显式传入 `--include-docx`。
- 转换质量依赖 LibreOffice 对源 `.doc` 的解析能力。
- Markdown 管道表无法表达复杂 Word 表格，因此项目使用 HTML 表格作为保真策略。
