# SQLBase Markdown Importer

这个项目把固定模板的灭火救援预案 Markdown 抽取为结构化 JSON，并写入本地 SQLite 数据库。

当前解析逻辑完全基于本地规则，不调用外部模型接口，也不需要 API key。`mdFile/` 下现有预案 Markdown 使用同一套 HTML 表格模板，本项目按这套模板抽取字段。

## 文件说明

- `MdToSQL/`: 工程化后的 Python 包，包含 CLI、Markdown 上下文解析、本地模板解析、字段标准化、SQLite 写入和追溯 JSON 输出。
- `import_plan.py`: 兼容入口，继续支持原来的 `python3 import_plan.py ...` 用法。
- `schema.sql`: SQLite 建表脚本，包含 14 张业务表和 `t_field_metadata` 字段昵称表。
- `data/sqlbase.db`: 默认数据库位置。
- `mdFile/`: 原始预案资料目录，每个预案包含 `.md`、`.docx` 和 `pic/` 图片。
- `output/json/`: 默认 JSON 追溯文件目录。
- `数据库表样式拆解.md`: 业务表拆解示例和字段说明。

## 初始化数据库

```bash
python3 import_plan.py --init-only --db data/sqlbase.db
```

这会读取 `schema.sql` 并创建 SQLite 数据库。

## 导入单个 Markdown

```bash
python3 import_plan.py "mdFile/203薛家爱心护理院/203薛家爱心护理院.md" --db data/sqlbase.db
```

导入流程：

1. 读取 Markdown。
2. 抽取预案编号、单位名称、站级和图片绝对路径等确定性线索。
3. 解析固定模板中的 HTML 表格，抽取基本情况、消防设施、重点部位、辅助决策和力量部署。
4. 标准化日期、电话、人数、面积、数量、容量等字段。
5. 按 `plan_id` 删除旧记录并重新写入。
6. 保存追溯 JSON 到 `output/json/`。

当前粒度约定：

- `t_risk_assessment`: 每份预案存一条，保存整段风险评估。
- `t_disposal_measure`: 每份预案存一条，保存整段处置对策。
- `t_communication`: 每份预案存一条，保存整段现场通信。
- `t_image_asset.source_path`: 保存图片绝对路径。
- `t_force_deployment`: 一辆车或一个力量任务一条记录。

## 调试 Markdown 线索

如果只想看脚本能从 Markdown 里稳定识别出哪些线索，不写数据库：

```bash
python3 import_plan.py "mdFile/203薛家爱心护理院/203薛家爱心护理院.md" --print-context
```

## 查询数据库

```bash
sqlite3 data/sqlbase.db "select plan_id, unit_name from t_plan_basic;"
sqlite3 data/sqlbase.db "select table_name, field_name, field_nickname from t_field_metadata limit 10;"
```

## 覆盖规则

重复导入同一个 `plan_id` 时，脚本会先删除该预案在所有业务表中的旧记录，再插入新的抽取结果。原始 Markdown、docx 和图片文件不会被修改或删除。

## 开发验证

```bash
PYTHONPYCACHEPREFIX=/tmp python3 -m py_compile import_plan.py MdToSQL/*.py
python3 import_plan.py --help
python3 import_plan.py "mdFile/203薛家爱心护理院/203薛家爱心护理院.md" --print-context
```
