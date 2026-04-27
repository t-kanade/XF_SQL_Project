"""Command line interface for importing one Markdown plan."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Optional, Sequence

from .database import import_payload, init_db
from .markdown_context import parse_markdown_context, print_context
from .normalizer import normalize_payload
from .parser import parse_local_payload
from .trace import write_trace_json


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="读取固定模板的灭火救援预案 Markdown，抽取结构化字段并导入 SQLite。"
    )
    parser.add_argument("markdown", nargs="?", help="要导入的 Markdown 文件。")
    parser.add_argument(
        "--db",
        default="data/sqlbase.db",
        help="SQLite 数据库路径。默认: data/sqlbase.db",
    )
    parser.add_argument(
        "--schema",
        default="schema.sql",
        help="SQLite 建表脚本路径。默认: schema.sql",
    )
    parser.add_argument(
        "--json-dir",
        default="output/json",
        help="追溯 JSON 文件目录。默认: output/json",
    )
    parser.add_argument(
        "--init-only",
        action="store_true",
        help="只根据 schema.sql 初始化 SQLite 数据库。",
    )
    parser.add_argument(
        "--print-context",
        action="store_true",
        help="打印本地解析出的 Markdown 线索并退出。",
    )
    return parser.parse_args(argv)


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parse_args(argv)
    db_path = Path(args.db)
    schema_path = Path(args.schema)

    if args.init_only:
        conn = init_db(db_path, schema_path)
        conn.close()
        print(f"Initialized SQLite database: {db_path}")
        return 0

    if not args.markdown:
        print("error: markdown path is required unless --init-only is used", file=sys.stderr)
        return 2

    markdown_path = Path(args.markdown)
    if not markdown_path.exists():
        print(f"error: Markdown file not found: {markdown_path}", file=sys.stderr)
        return 2

    try:
        context = parse_markdown_context(markdown_path)
        if args.print_context:
            print_context(context)
            return 0

        raw_payload = parse_local_payload(context)
        plan_id, normalized_data = normalize_payload(raw_payload, context)

        json_path = write_trace_json(
            json_dir=Path(args.json_dir),
            plan_id=plan_id,
            markdown_path=markdown_path,
            data=normalized_data,
        )

        conn = init_db(db_path, schema_path)
        try:
            import_payload(conn, plan_id, normalized_data)
        finally:
            conn.close()
    except (FileNotFoundError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    print(f"Imported plan_id={plan_id}")
    print(f"SQLite database: {db_path}")
    print(f"Trace JSON: {json_path}")
    return 0
