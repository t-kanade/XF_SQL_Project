# QASys 代码代理指南

## 项目概览

QASys 是一个本机演示用“灭火预案智能查询”工具。用户在网页或命令行输入自然语言问题，后端调用 Kimi 生成 SQLite `SELECT`，校验 SQL 安全性后只读查询 `sqlbase.db`，再把结果以单条详情或多行表格展示。

主要入口：

- `server.py`: FastAPI 网页服务，提供 `/`、`/api/health`、`/api/query`。
- `agent.py`: 命令行入口，支持健康检查、一次性查询、返回行数限制和数据库路径覆盖。
- `qasys_agent/`: 后端核心包。
- `web/`: 无构建步骤的静态前端。
- `tests/`: `unittest` 测试，目前覆盖 SQL 安全校验。
- `translate-nl-to-sql/`: 本项目的自然语言到 SQL 参考技能和 SQLBase schema 说明。
- `sqlbase.db`: 本机 SQLite 数据库，查询对象。

项目根目录目前没有 `pyproject.toml`、`package.json`、`Cargo.toml`、`Dockerfile` 或 CI 配置。依赖声明在 `requirements.txt`，运行时配置在本地 `.env`。

## 技术栈和运行架构

- 语言: Python 3，前端为原生 HTML/CSS/JavaScript。
- 后端: FastAPI + Uvicorn。
- 数据库: SQLite，本项目通过 URI `mode=ro` 只读打开，并执行 `PRAGMA query_only = ON`。
- 模型接口: `qasys_agent/kimi_client.py` 使用 `urllib.request` 调用 OpenAI-compatible Kimi `/chat/completions` 接口。
- 前端通信: `POST /api/query` 返回 `application/x-ndjson` 流，前端逐行消费阶段事件和最终结果。

一次查询的主要流程：

1. `server.py` 或 `agent.py` 调用 `load_settings()` 读取 `.env`、校验数据库路径和限制参数。
2. `runner.py` 使用 `SQLiteDatabase.inspect_schema()` 和 `load_field_metadata()` 读取动态 schema 与 `t_field_metadata` 中文字段名。
3. `prompt.py` 读取 `translate-nl-to-sql/references/sqlbase-schema.md`，与动态 schema 一起构造 Kimi 提示词。
4. Kimi 必须返回 `{"sql":"SELECT ..."}` 形状的 JSON；`extract_sql()` 也兼容少量 fenced code 或裸 SQL。
5. `sql_guard.normalize_select_sql()` 去注释、拆语句、禁止写入/管理 token，只允许单条 `SELECT` 或 `WITH` 查询。
6. 执行前先跑 `EXPLAIN QUERY PLAN`，再通过 `SQLiteDatabase.execute_select()` 包裹外层 `LIMIT ?`，默认最多返回 50 行。
7. `output.py` 用 `t_field_metadata` 把 ASCII 字段名尽量转为中文列名，并处理重复列名和 bytes 值。
8. `history.py` 把查询历史追加到 `SearchHistory/search_history.jsonl`，记录问题、SQL、成功状态、行数、错误和是否重试，不保存完整结果。

## 代码组织

`qasys_agent/config.py`

- 定义 `Settings`、`ConfigError`、`PROJECT_ROOT`。
- 自带轻量 `.env` 解析器，不依赖 `python-dotenv`。
- 支持 `DATABASE_PATH`、`SEARCH_HISTORY_DIR`、`KIMI_BASE_URL`、`KIMI_MODEL`、`KIMI_API_KEY`、`KIMI_REQUEST_TIMEOUT`、`DEFAULT_LIMIT`。

`qasys_agent/db.py`

- SQLite schema 检查和只读查询封装。
- 数据结构包括 `ColumnInfo`、`ForeignKeyInfo`、`TableInfo`、`FieldMetadata`、`QueryResult`。
- `render_schema_context()` 为模型提示词生成紧凑 schema 文本。

`qasys_agent/prompt.py`

- 存放业务映射规则和提示词构造。
- 明确要求模型只返回紧凑 JSON、每个输出表达式都带中文别名、默认不主动加 `LIMIT`。
- `load_reference_context()` 优先读取 `translate-nl-to-sql/references/sqlbase-schema.md`。

`qasys_agent/sql_guard.py`

- 负责 SELECT-only SQL 校验。
- 禁止 `INSERT`、`UPDATE`、`DELETE`、`DROP`、`ALTER`、`CREATE`、`PRAGMA`、`ATTACH`、`VACUUM`、`load_extension` 等 token。
- 会忽略字符串字面量内的禁用词，也会剥离 SQL 注释后再判断。

`qasys_agent/runner.py`

- 高层编排模块。
- `run_question()` 用于命令行 JSON 输出。
- `run_question_events()` 用于网页 NDJSON 流式阶段事件。
- 首次 SQL 校验或执行失败时，默认会让 Kimi 自动修复一次；命令行可用 `--no-retry` 关闭。

`web/index.html`、`web/app.js`、`web/styles.css`

- 前端没有打包器或 npm 依赖。
- `app.js` 调用 `/api/health` 显示模型、表数量、字段名数量。
- 查询时展示阶段: 理解问题、生成 SQL、校验 SQL、查询数据库、整理结果；修复 SQL 事件会显示在校验阶段。

`translate-nl-to-sql/`

- `SKILL.md` 描述自然语言到 SQL 的工作流。
- `references/sqlbase-schema.md` 是 SQLBase 业务词、表、字段中文名、同义词和示例 SQL 的主要参考。
- `scripts/inspect_sqlite_schema.py <db-path>` 可为任意 SQLite 数据库生成 Markdown schema 报告。

## 数据库结构要点

`sqlbase.db` 是 SQLite 数据库。核心主键是 `t_plan_basic.plan_id`，大多数明细表通过 `plan_id` 关联预案。

当前数据库表：

- `t_plan_basic`: 预案编号、站级、单位名称等根表信息。
- `t_plan_document`: 编制单位、修订时间、制定人、审核人。
- `t_unit_basic_info`: 单位地址、联系人、建筑、面积、性质、毗邻建筑、辖区中队行驶路线及时间。
- `t_fire_facility_summary`: 消防控制室、报警、喷淋、广播、防排烟、消火栓、楼梯、安全出口。
- `t_water_source`: 水源类型、数量、位置、总容量、补给方式、备注。
- `t_fire_pump`: 消防泵类型、数量、扬程、流量、水泵接合器。
- `t_key_part`: 重点部位、位置、建筑结构、使用性质、层高、主要危险性。
- `t_key_prompt`: 重点提示内容。
- `t_image_asset`: 图片序号、图片名称、图片路径。
- `t_risk_assessment`: 风险内容。
- `t_disposal_measure`: 措施类型、措施序号、措施内容、备注。
- `t_disaster_scenario`: 灾情假设名称和内容。
- `t_communication`: 通信序号和通信内容。
- `t_force_deployment`: 力量阶段、作战单位、调集车辆、任务分工。
- `t_field_metadata`: 表字段到中文字段名的权威映射。

写 SQL 或改提示词时，优先使用 `t_field_metadata.field_nickname` 和 `translate-nl-to-sql/references/sqlbase-schema.md`。单位名称过滤通常锚定 `t_plan_basic b`，用 `b.unit_name LIKE '%关键词%'`，明细表按 `plan_id` join。

## 构建、运行和测试命令

创建环境并安装依赖：

```bash
cd /Users/lynk/Documents/QASys
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

启动网页服务：

```bash
python server.py
```

服务默认监听：

```text
http://127.0.0.1:8000
```

命令行健康检查：

```bash
python agent.py --healthcheck
```

命令行查询：

```bash
python agent.py "查询常州工学院新北校区的水源信息"
python agent.py --limit 20 "统计各类灭火措施出现次数"
python agent.py --no-retry "查询爱心敬老院的重点部位和主要危险性"
```

运行测试：

```bash
python -m unittest discover -s tests
```

检查 SQLite schema：

```bash
python translate-nl-to-sql/scripts/inspect_sqlite_schema.py sqlbase.db
```

## 配置和本地文件

`.env` 是本机私密配置，已在 `.gitignore` 中忽略。README 中列出的主要变量如下：

```text
KIMI_API_KEY=...
KIMI_BASE_URL=https://api.moonshot.cn/v1
KIMI_MODEL=kimi-k2-thinking
DATABASE_PATH=/Users/lynk/Documents/QASys/sqlbase.db
DEFAULT_LIMIT=50
SEARCH_HISTORY_DIR=SearchHistory
KIMI_REQUEST_TIMEOUT=60
```

`.gitignore` 忽略 `.env`、`.venv/`、`__pycache__/`、`*.py[cod]`、`.pytest_cache/`、`.DS_Store`、`SearchHistory/*` 和 `output/`，但保留 `SearchHistory/.gitkeep`。当前目录本身不是 Git 仓库。

## 开发约定

- 项目文档、界面文本、领域术语主要使用中文；Python docstring 和部分错误信息使用英文。新增用户可见文本时优先保持现有中文风格。
- Python 代码使用类型标注、`dataclass(frozen=True)`、小型函数和标准库优先的实现方式。
- 目前没有格式化器或 linter 配置文件；修改时保持现有 Black-like 4 空格缩进和清晰导入顺序。
- 不要把 Kimi API key、完整查询结果、`.env` 内容或 `SearchHistory` 内容写入文档或测试输出。
- 前端是静态资源，不要引入 npm 构建链，除非任务明确要求。
- 改自然语言到 SQL 行为时，同时检查 `qasys_agent/prompt.py`、`translate-nl-to-sql/SKILL.md` 和 `translate-nl-to-sql/references/sqlbase-schema.md` 是否需要一致更新。
- 改数据库字段映射时，以实际 SQLite schema 和 `t_field_metadata` 为准，不要只凭业务名称猜表名或字段名。

## 测试策略

当前自动化测试只有 `tests/test_sql_guard.py`，覆盖：

- 接受简单 `SELECT`。
- 接受 `UNION SELECT`。
- 拒绝写入语句。
- 拒绝多语句。
- 拒绝 `load_extension`。
- 忽略字符串字面量内的禁用词。

新增 SQL 安全规则时，应优先补充 `SQLGuardTests`。改 `runner.py`、`prompt.py` 或 `db.py` 时，至少运行：

```bash
python -m unittest discover -s tests
python agent.py --healthcheck
```

需要真实查询 Kimi 时，必须保证 `.env` 里有有效 `KIMI_API_KEY`，并注意这会访问外部接口。

## 安全注意事项

- 应用设计目标是只读查询，不应加入数据库写入路径。
- 保持 `SQLiteDatabase.connect()` 的 `mode=ro` 和 `PRAGMA query_only = ON`。
- 保持 `normalize_select_sql()` 对单条语句和禁用 token 的校验。
- 执行模型生成 SQL 前必须继续使用 `EXPLAIN QUERY PLAN`。
- `execute_select()` 的外层 `LIMIT ?` 是返回行数保护，不要移除。
- `KIMI_API_KEY` 缺失时应继续返回清晰错误，不要在日志或响应中泄露密钥。
- 查询历史只记录必要元数据，不保存完整结果；如需扩展历史格式，要确认不会保存敏感查询结果。

## 部署状态

仓库内没有 Docker、systemd、云部署或 CI/CD 配置。README 描述的运行方式是本机启动 `python server.py` 并访问 `http://127.0.0.1:8000`。
