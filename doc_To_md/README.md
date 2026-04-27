# Word to Markdown Converter

这个项目提供一个批量 `.doc` 转 Markdown 工具：

- 默认自动扫描 `docFile/` 目录下的 `.doc` 文件
- 每个 `.doc` 文件先通过 LibreOffice `soffice` 转成 `.docx`
- 每个文件都会在 `output/` 下生成一个同名文件夹
- 图片会抽取到同名输出文件夹下的 `pic/` 文件夹
- 文本和图片引用会写入 Markdown
- 复杂表格会输出为 HTML `<table>`，保留 `rowspan` / `colspan` 合并关系

## 环境要求

需要 Python 3 和 LibreOffice。

macOS 可安装 LibreOffice 后直接使用。脚本会自动查找：

```text
/Applications/LibreOffice.app/Contents/MacOS/soffice
```

如果系统已经把 `soffice` 或 `libreoffice` 加入 `PATH`，脚本也会自动使用。

脚本只使用 Python 标准库，不需要额外安装 Python 包。

## 基本用法

把 `.doc` 文件放到 `docFile/` 目录下：

```text
docFile/
  101常州工学院新北校区.doc
  203薛家爱心护理院.doc
```

然后在项目根目录运行：

```bash
python3 scripts/word_to_markdown.py
```

默认输出到：

```text
output/<原文件名>/
```

例如：

```text
output/101常州工学院新北校区/
  101常州工学院新北校区.docx
  101常州工学院新北校区.md
  pic/
    image1.png
    image2.jpeg
    ...
```

## 指定输入或输出目录

```bash
python3 scripts/word_to_markdown.py --input-dir docFile --output-root output
```

脚本会在输出根目录下自动为每个文档创建同名文件夹：

```text
output/input/input.md
output/input/pic/
```

## 转换单个文件

```bash
python3 scripts/word_to_markdown.py "docFile/input.doc"
```

单个文件也会输出到 `output/<原文件名>/`。

## 批量包含 DOCX

默认批处理只扫描 `.doc` 文件。如果需要同时扫描 `.docx`，使用：

```bash
python3 scripts/word_to_markdown.py --include-docx
```

## 表格说明

Markdown 管道表无法表达 Word 里的跨行、跨列合并单元格。为了尽量不失真，脚本会把 Word 表格转换成 HTML 表格，例如：

```html
<td rowspan="5">单位基本情况</td>
<td colspan="4">常州工学院新北校区</td>
```

大多数 Markdown 渲染器都支持内嵌 HTML 表格。

## 故障排查

如果提示找不到 LibreOffice，请先确认 `soffice` 可用：

```bash
which soffice
```

如果没有输出，请安装 LibreOffice，或把 `soffice` 所在目录加入 `PATH`。

如果转换失败，通常是源 `.doc` 文件本身损坏，或 LibreOffice 无法正确打开该文件。可以先用 LibreOffice 手动打开源文件确认。

## 代码结构

```text
scripts/word_to_markdown.py              # 命令行入口
scripts/word_to_markdown_lib/cli.py      # 参数解析
scripts/word_to_markdown_lib/batch.py    # 批量扫描和单文件调度
scripts/word_to_markdown_lib/soffice.py  # .doc -> .docx
scripts/word_to_markdown_lib/converter.py      # .docx -> Markdown
scripts/word_to_markdown_lib/docx_package.py   # DOCX 包结构和关系解析
scripts/word_to_markdown_lib/formatting.py     # Markdown/HTML 文本格式化
```
