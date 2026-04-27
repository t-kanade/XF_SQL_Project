"""SQLite schema inspection and read-only query execution."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class ColumnInfo:
    name: str
    type: str
    not_null: bool
    primary_key: bool


@dataclass(frozen=True)
class ForeignKeyInfo:
    column: str
    ref_table: str
    ref_column: str


@dataclass(frozen=True)
class TableInfo:
    name: str
    columns: list[ColumnInfo]
    foreign_keys: list[ForeignKeyInfo]


@dataclass(frozen=True)
class FieldMetadata:
    table_name: str
    field_name: str
    field_nickname: str


@dataclass(frozen=True)
class QueryResult:
    columns: list[str]
    rows: list[tuple[Any, ...]]
    truncated: bool


class SQLiteDatabase:
    """A tiny read-only SQLite wrapper tailored for this agent."""

    def __init__(self, path: Path):
        self.path = path

    def connect(self) -> sqlite3.Connection:
        uri = f"{self.path.resolve().as_uri()}?mode=ro"
        conn = sqlite3.connect(uri, uri=True)
        conn.execute("PRAGMA query_only = ON")
        return conn

    def inspect_schema(self) -> list[TableInfo]:
        with self.connect() as conn:
            table_rows = conn.execute(
                """
                SELECT name
                FROM sqlite_master
                WHERE type = 'table' AND name NOT LIKE 'sqlite_%'
                ORDER BY name
                """
            ).fetchall()
            tables: list[TableInfo] = []
            for (table_name,) in table_rows:
                columns = [
                    ColumnInfo(
                        name=row[1],
                        type=row[2] or "",
                        not_null=bool(row[3]),
                        primary_key=bool(row[5]),
                    )
                    for row in conn.execute(f'PRAGMA table_info("{table_name}")')
                ]
                foreign_keys = [
                    ForeignKeyInfo(
                        column=row[3],
                        ref_table=row[2],
                        ref_column=row[4],
                    )
                    for row in conn.execute(f'PRAGMA foreign_key_list("{table_name}")')
                ]
                tables.append(
                    TableInfo(
                        name=table_name,
                        columns=columns,
                        foreign_keys=foreign_keys,
                    )
                )
            return tables

    def load_field_metadata(self) -> list[FieldMetadata]:
        with self.connect() as conn:
            exists = conn.execute(
                """
                SELECT 1
                FROM sqlite_master
                WHERE type = 'table' AND name = 't_field_metadata'
                """
            ).fetchone()
            if not exists:
                return []

            rows = conn.execute(
                """
                SELECT table_name, field_name, field_nickname
                FROM t_field_metadata
                ORDER BY table_name, field_name
                """
            ).fetchall()
        return [
            FieldMetadata(
                table_name=row[0],
                field_name=row[1],
                field_nickname=row[2],
            )
            for row in rows
        ]

    def explain(self, sql: str) -> None:
        with self.connect() as conn:
            conn.execute(f"EXPLAIN QUERY PLAN {sql}").fetchall()

    def execute_select(self, sql: str, *, limit: int) -> QueryResult:
        query_limit = limit + 1
        wrapped_sql = f"SELECT * FROM ({sql}) AS qasys_agent_result LIMIT ?"
        with self.connect() as conn:
            cursor = conn.execute(wrapped_sql, (query_limit,))
            fetched = cursor.fetchall()
            columns = [column[0] for column in cursor.description or []]

        truncated = len(fetched) > limit
        if truncated:
            fetched = fetched[:limit]
        return QueryResult(columns=columns, rows=fetched, truncated=truncated)


def render_schema_context(
    schema: list[TableInfo],
    metadata: list[FieldMetadata],
    *,
    max_metadata_rows: int = 500,
) -> str:
    """Render compact schema context for the model prompt."""
    lines: list[str] = []
    lines.append("# SQLite schema")
    for table in schema:
        lines.append(f"## {table.name}")
        column_text = ", ".join(
            f"{column.name} {column.type}".strip() for column in table.columns
        )
        lines.append(f"Columns: {column_text}")
        for fk in table.foreign_keys:
            lines.append(f"FK: {fk.column} -> {fk.ref_table}.{fk.ref_column}")

    if metadata:
        lines.append("# Chinese field nicknames from t_field_metadata")
        for item in metadata[:max_metadata_rows]:
            lines.append(
                f"- {item.table_name}.{item.field_name} => {item.field_nickname}"
            )
    return "\n".join(lines)
