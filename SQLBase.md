# SQLBase 项目代理说明

本项目把固定模板的灭火救援预案 Markdown 抽取为结构化 JSON，并写入本地 SQLite 数据库。项目文档、字段说明和业务内容主要使用中文；修改说明、提交说明和新增文档也应优先使用中文。

当前项目根目录没有 `pyproject.toml`、`package.json`、`Cargo.toml`、`requirements.txt`、`Makefile` 或 Docker 配置。这里不是一个打包应用，而是一个本地 Python CLI 工具。解析逻辑已经从单文件脚本拆分到 `MdToSQL/` 包中，`import_plan.py` 只保留兼容入口。

项目不再包含外部模型或 API 调用逻辑。`mdFile/` 下现有 Markdown 使用固定 HTML 表格模板，导入过程完全依赖本地解析规则，不需要 API key。

## 项目结构

- `MdToSQL/`: 核心 Python 包。
- `MdToSQL/cli.py`: 命令行入口，负责参数解析、流程编排和错误处理。
- `MdToSQL/constants.py`: 业务表、字段顺序和字段类型集合。
- `MdToSQL/html_tables.py`: HTML `<table>` 解析工具。
- `MdToSQL/markdown_context.py`: Markdown 读取、片段拆分、预案编号/单位名称/站级/图片线索抽取。
- `MdToSQL/parser.py`: 固定模板本地业务解析，包括基本情况、消防设施、重点部位、辅助决策和力量部署。
- `MdToSQL/normalizer.py`: 日期、电话、数字、有无值、`plan_id` 等字段标准化。
- `MdToSQL/database.py`: SQLite 初始化、插入和按 `plan_id` 覆盖导入。
- `MdToSQL/trace.py`: 追溯 JSON 文件名和内容输出。
- `import_plan.py`: 兼容入口，继续支持 `python3 import_plan.py ...`。
- `schema.sql`: SQLite 建表脚本，包含 14 张业务表和 `t_field_metadata` 字段昵称表。
- `README.md`: 项目使用说明。
- `.gitignore`: 当前忽略 `.env`、`.DS_Store`、`__pycache__/`、`*.pyc`。
- `data/sqlbase.db`: 默认 SQLite 数据库位置。
- `mdFile/`: 原始预案资料目录。每个预案一个子目录，包含同名 `.md`、同名 `.docx` 和 `pic/` 图片目录。
- `output/json/`: 默认追溯 JSON 输出目录，文件名来自标准化后的 `plan_id`，例如 `YLLTQZ_203.json`。
- `数据库表样式拆解.md`: 以 `203薛家爱心护理院` 为例说明业务表拆分、字段含义和样例值。

## 技术栈和运行方式

- 语言: Python 3。
- 依赖: 当前代码只使用 Python 标准库，包括 `argparse`、`datetime`、`html.parser`、`json`、`pathlib`、`re`、`sqlite3`。
- 数据库: SQLite。默认数据库路径是 `data/sqlbase.db`，默认 schema 路径是 `schema.sql`。
- 运行形态: 本地 CLI + 本地 SQLite + 本地 Markdown/docx/image 数据源。

常用命令:

```bash
python3 import_plan.py --help
python3 import_plan.py --init-only --db data/sqlbase.db
python3 import_plan.py "mdFile/203薛家爱心护理院/203薛家爱心护理院.md" --print-context
python3 import_plan.py "mdFile/203薛家爱心护理院/203薛家爱心护理院.md" --db data/sqlbase.db
sqlite3 data/sqlbase.db "select plan_id, unit_name from t_plan_basic order by plan_id;"
```

`--print-context` 只运行本地确定性线索抽取，不写数据库，适合作为修改解析逻辑后的快速检查。

## 导入流程

`MdToSQL.cli.main()` 是主流程:

1. 解析命令行参数。
2. `--init-only` 时只执行 `schema.sql` 初始化 SQLite。
3. 读取 Markdown，构造 `parse_markdown_context()` 上下文。
4. `--print-context` 时输出 `plan_id_hint`、`unit_name_hint`、`station_level_hint` 和图片线索后退出。
5. `parse_local_payload()` 解析固定模板表格和力量部署。
6. `normalize_payload()` 标准化日期、电话、整数、面积、容量、有无值、`plan_id` 等字段。
7. `write_trace_json()` 写入 `output/json/` 追溯文件。
8. `init_db()` 确保数据库和 schema 存在。
9. `import_payload()` 先按 `plan_id` 删除旧记录，再插入新的结构化数据。

重复导入同一个 `plan_id` 会删除该预案在所有业务表中的旧记录，再写入新结果。原始 Markdown、docx 和图片不会被脚本修改。

## 业务表

一份预案一条:

- `t_plan_basic`
- `t_plan_document`
- `t_unit_basic_info`
- `t_fire_facility_summary`
- `t_key_prompt`

一份预案多条:

- `t_water_source`
- `t_fire_pump`
- `t_key_part`
- `t_image_asset`
- `t_risk_assessment`
- `t_disposal_measure`
- `t_disaster_scenario`
- `t_communication`
- `t_force_deployment`

`t_plan_basic.plan_id` 是主键。其他业务表通过 `plan_id` 外键关联，并使用 `ON DELETE CASCADE`。`t_field_metadata` 保存字段中文昵称，用于查询和展示字段含义。

## 数据约定

- `plan_id` 使用预案编号，例如 `YLLTQZ 203`。
- `t_image_asset.source_path` 保存图片绝对路径。
- 日期标准化为 `YYYY-MM-DD`。
- 电话字段提取手机号，多个手机号用英文逗号连接。
- 人数、数量、面积、容量等尽量标准化为数字；`无`、`没有`、`不涉及`、`暂无` 在数值字段中会转为 `0`。
- `building_height` 和 `building_floors` 保留原文文本，不做数值化。
- `t_risk_assessment`、`t_disposal_measure`、`t_communication` 每份预案各保存整段文本为一条记录。
- `t_force_deployment` 的粒度是一辆车或一个力量任务一条记录，字段包括 `stage`、`force_unit`、`vehicle`、`task`。

## 修改约定

- 如果新增或改名业务字段，必须同步修改 `schema.sql`、`MdToSQL/constants.py`、相关标准化逻辑和 `t_field_metadata`。
- 如果新增业务表，必须判断它属于 `ONE_TO_ONE_TABLES` 还是 `ONE_TO_MANY_TABLES`，并更新 `TABLE_COLUMNS`、导入顺序、覆盖逻辑和本地解析逻辑。
- 修改本地解析逻辑时，优先保持对现有 HTML `<table>` Markdown 的兼容。当前源文件大量使用 HTML 表格，而不是标准 Markdown 表格。
- 不要随意覆盖或删除 `mdFile/` 下的原始 `.md`、`.docx`、`pic/` 文件；它们是可追溯数据源。
- 如果模板格式发生变化，先用 `--print-context` 和临时数据库验证 4 份 Markdown 的解析结果，再更新正式数据库和 `output/json/`。

## 测试和验证

项目当前没有自动化测试目录，也没有 `pytest`、`unittest`、CI 或部署脚本。修改后可用下面的命令做本地验证:

```bash
PYTHONPYCACHEPREFIX=/tmp python3 -m py_compile import_plan.py MdToSQL/*.py
python3 import_plan.py --help
python3 import_plan.py "mdFile/203薛家爱心护理院/203薛家爱心护理院.md" --print-context
sqlite3 data/sqlbase.db "select plan_id, unit_name from t_plan_basic order by plan_id;"
```

需要验证完整导入时，建议先写入临时数据库和临时 JSON 目录:

```bash
python3 import_plan.py "mdFile/203薛家爱心护理院/203薛家爱心护理院.md" --db /tmp/sqlbase-test.db --json-dir /tmp/sqlbase-json
```

确认结果后，再写入默认 `data/sqlbase.db` 和 `output/json/`。

## 安全和部署

本项目没有服务端进程、前端构建或部署流程。运行形态是本地 CLI + 本地 SQLite。

安全注意事项:

- `data/sqlbase.db` 是本地数据库文件，完整导入会修改它。
- `output/json/` 是本地解析结果的追溯文件，可能包含原始字段内容和绝对文件路径。
- 原始预案资料在 `mdFile/` 下，修改脚本时不要破坏这些源文件。
