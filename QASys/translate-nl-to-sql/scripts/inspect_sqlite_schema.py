#!/usr/bin/env python3
"""Emit a compact Markdown schema report for a SQLite database."""

from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path


def quote_ident(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def table_names(conn: sqlite3.Connection) -> list[str]:
    rows = conn.execute(
        """
        SELECT name
        FROM sqlite_master
        WHERE type = 'table'
          AND name NOT LIKE 'sqlite_%'
        ORDER BY name
        """
    ).fetchall()
    return [row[0] for row in rows]


def has_table(conn: sqlite3.Connection, name: str) -> bool:
    row = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?",
        (name,),
    ).fetchone()
    return row is not None


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Print tables, columns, foreign keys, and t_field_metadata nicknames for SQLite."
    )
    parser.add_argument("database", help="Path to the SQLite .db file")
    args = parser.parse_args()

    db_path = Path(args.database).expanduser()
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row

    print(f"# SQLite Schema: `{db_path}`")
    print()
    print("## Tables")
    print()

    for table in table_names(conn):
        print(f"### `{table}`")
        print()
        print("| Column | Type | Not Null | Primary Key | Default |")
        print("|---|---|---:|---:|---|")
        for col in conn.execute(f"PRAGMA table_info({quote_ident(table)})"):
            default = "" if col["dflt_value"] is None else str(col["dflt_value"])
            print(
                f"| `{col['name']}` | {col['type']} | {col['notnull']} | {col['pk']} | {default} |"
            )

        fks = conn.execute(f"PRAGMA foreign_key_list({quote_ident(table)})").fetchall()
        if fks:
            print()
            print("| FK Column | References |")
            print("|---|---|")
            for fk in fks:
                print(f"| `{fk['from']}` | `{fk['table']}.{fk['to']}` |")
        print()

    if has_table(conn, "t_field_metadata"):
        print("## Field Nicknames")
        print()
        print("| Table | Field | Nickname |")
        print("|---|---|---|")
        rows = conn.execute(
            """
            SELECT table_name, field_name, field_nickname
            FROM t_field_metadata
            ORDER BY table_name, field_name
            """
        )
        for row in rows:
            print(
                f"| `{row['table_name']}` | `{row['field_name']}` | {row['field_nickname']} |"
            )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
