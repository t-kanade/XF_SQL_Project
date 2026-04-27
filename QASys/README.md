# QASys 灭火预案智能查询

这是一个本机演示用网页查询工具：你在浏览器里输入灭火预案相关问题，后端调用 Kimi 生成 SQLite `SELECT`，执行 `/Users/lynk/Documents/QASys/sqlbase.db`，再把结果展示为单条详情或多行表格。

## 运行方式

建议先创建虚拟环境：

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

然后打开：

```text
http://127.0.0.1:8000
```

页面会以流式状态展示“理解问题 / 生成 SQL / 校验 SQL / 查询数据库 / 整理结果”。

## 命令行

自检本地配置和数据库：

```bash
python agent.py --healthcheck
```

发起一次查询：

```bash
python agent.py "查询常州工学院新北校区的水源信息"
```

限制返回行数：

```bash
python agent.py --limit 20 "统计各类灭火措施出现次数"
```

命令行入口仍可用，但主要演示入口是 `python server.py`。

## 输出格式

后端查询接口 `/api/query` 返回 NDJSON 流，最终结果 payload 包括：

- `sql`: Kimi 生成并通过安全校验的 SQL。
- `row_count`: 本次返回行数。
- `truncated`: 是否因为行数限制被截断。
- `retry_used`: 首次 SQL 失败时，是否自动让 Kimi 修复过一次。
- `results`: 查询结果，列名会尽量使用中文别名。

## 安全策略

- SQLite 以只读模式打开，并启用 `PRAGMA query_only = ON`。
- 只允许单条 `SELECT` 查询。
- 禁止 `INSERT`、`UPDATE`、`DELETE`、`DROP`、`ALTER`、`CREATE`、`PRAGMA`、`ATTACH`、`VACUUM` 等写入或管理语句。
- 执行前会先跑 `EXPLAIN QUERY PLAN` 校验表名和字段名。
- 默认最多返回 50 行，可用 `--limit` 调整。

## 查询历史

查询历史会写入：

```text
/Users/lynk/Documents/QASys/SearchHistory/search_history.jsonl
```

默认记录问题、SQL、是否成功、返回行数和错误信息，不保存完整结果。

## 配置

配置位于本地 `.env` 文件，已加入 `.gitignore`。主要变量：

```text
KIMI_API_KEY=...
KIMI_BASE_URL=https://api.moonshot.cn/v1
KIMI_MODEL=kimi-k2-thinking
DATABASE_PATH=/Users/lynk/Documents/QASys/sqlbase.db
DEFAULT_LIMIT=50
SEARCH_HISTORY_DIR=SearchHistory
KIMI_REQUEST_TIMEOUT=60
```

## 测试

运行最小测试：

```bash
python -m unittest discover -s tests
```
