---
name: translate-nl-to-sql
description: Convert human natural-language database questions into accurate SQL with explicit reasoning from business terms to tables and fields. Use when the user asks for SQL generation, natural-language-to-SQL translation, database question interpretation, schema/field mapping, Chinese business term mapping to database columns, or wants SQL plus analysis for a specific database such as SQLite SQLBase.
---

# Translate Natural Language To SQL

## Workflow

Use a database-specific mapping before writing SQL. Never infer table or column names from memory when schema files, metadata tables, or reference mappings are available.

1. Identify the target database and SQL dialect.
   - For this workspace's SQLBase SQLite database, read `references/sqlbase-schema.md`.
   - For another SQLite database, run `scripts/inspect_sqlite_schema.py <db-path>` and use the output as the mapping source.
   - If the database exposes `t_field_metadata(table_name, field_name, field_nickname)`, treat it as the authoritative Chinese field-name map.

2. Parse the user's question into:
   - Intent: list, lookup, count, aggregate, compare, rank, filter, join, or explain.
   - Entities: unit names, plan IDs, categories, locations, time terms, object types.
   - Output fields: what the user wants to see.
   - Filters: exact matches, fuzzy matches, category synonyms, ranges, null/non-null conditions.
   - Aggregation: whether words like "常见", "数量", "最多", "平均", "分布" require `COUNT`, `GROUP BY`, `ORDER BY`, or `LIMIT`.

3. Map business terms to schema terms.
   - Prefer exact `field_nickname` matches, then known synonyms in the database reference, then sample values.
   - Prefer `t_plan_basic.unit_name` for unit-name filters when available; join detail tables through `plan_id`.
   - If a user term maps to multiple plausible fields, show the alternatives or choose the conservative one and state the assumption.
   - If the database has no matching category, say so and offer a broader synonym match instead of silently changing intent.

4. Write SQL.
   - Default to read-only `SELECT` unless the user explicitly asks for mutation.
   - Use Chinese output aliases, for example `b.unit_name AS "单位名称"`.
   - Keep joins minimal and justified by the mapping.
   - Use parameterizable predicates in explanations; use literals only when answering the user's concrete example.
   - For SQLite, use `LIKE '%关键词%'` for fuzzy Chinese text matching and double quotes for aliases.

5. Validate before answering.
   - Check that every table and field exists.
   - For local SQLite databases, run the query or at least `EXPLAIN QUERY PLAN` when safe and useful.
   - If execution returns no rows, distinguish "SQL is invalid" from "schema has no matching data".

## Response Shape

For SQL-generation answers, return:

1. `分析思路`: brief mapping from natural language to tables, fields, joins, and filters.
2. `SQL`: one runnable query.
3. `字段映射`: only the key mappings used.
4. `结果/注意`: include result summary if executed, or ambiguity/no-data notes if not.

When the user asks several questions, repeat the structure per question.

## Resources

- `references/sqlbase-schema.md`: SQLBase-specific table relationships, Chinese field map, business synonyms, and example query patterns.
- `scripts/inspect_sqlite_schema.py`: emit a Markdown schema and `t_field_metadata` report for any SQLite database.
