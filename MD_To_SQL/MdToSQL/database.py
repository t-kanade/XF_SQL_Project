"""SQLite initialization and import operations."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any, Mapping

from .constants import ONE_TO_MANY_TABLES, ONE_TO_ONE_TABLES, TABLE_COLUMNS


def init_db(db_path: Path, schema_path: Path) -> sqlite3.Connection:
    if not schema_path.exists():
        raise FileNotFoundError(f"Schema file not found: {schema_path}")
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(schema_path.read_text(encoding="utf-8"))
    conn.commit()
    return conn


def insert_row(conn: sqlite3.Connection, table: str, row: Mapping[str, Any]) -> None:
    columns = [field for field in TABLE_COLUMNS[table] if field != "id"]
    placeholders = ", ".join("?" for _ in columns)
    column_sql = ", ".join(columns)
    sql = f"INSERT INTO {table} ({column_sql}) VALUES ({placeholders})"
    conn.execute(sql, [row.get(column) for column in columns])


def import_payload(conn: sqlite3.Connection, plan_id: str, data: Mapping[str, Any]) -> None:
    conn.execute("PRAGMA foreign_keys = ON")
    with conn:
        conn.execute("DELETE FROM t_plan_basic WHERE plan_id = ?", (plan_id,))
        insert_row(conn, "t_plan_basic", data["t_plan_basic"])
        for table in ONE_TO_ONE_TABLES:
            if table == "t_plan_basic":
                continue
            insert_row(conn, table, data[table])
        for table in ONE_TO_MANY_TABLES:
            for row in data[table]:
                insert_row(conn, table, row)
