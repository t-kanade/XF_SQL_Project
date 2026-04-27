"""JSON-safe result formatting."""

from __future__ import annotations

import base64
import re
from typing import Any

from qasys_agent.db import FieldMetadata, QueryResult


ASCII_IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def _metadata_lookup(metadata: list[FieldMetadata]) -> dict[str, str]:
    lookup: dict[str, str] = {}
    conflicts: set[str] = set()
    for item in metadata:
        existing = lookup.get(item.field_name)
        if existing and existing != item.field_nickname:
            conflicts.add(item.field_name)
        else:
            lookup[item.field_name] = item.field_nickname
    for field in conflicts:
        lookup.pop(field, None)
    return lookup


def _dedupe_columns(columns: list[str]) -> list[str]:
    seen: dict[str, int] = {}
    result: list[str] = []
    for column in columns:
        count = seen.get(column, 0) + 1
        seen[column] = count
        result.append(column if count == 1 else f"{column}({count})")
    return result


def display_columns(columns: list[str], metadata: list[FieldMetadata]) -> list[str]:
    lookup = _metadata_lookup(metadata)
    rendered: list[str] = []
    for column in columns:
        bare_column = column.rsplit(".", 1)[-1]
        if ASCII_IDENTIFIER.match(bare_column) and bare_column in lookup:
            rendered.append(lookup[bare_column])
        else:
            rendered.append(column)
    return _dedupe_columns(rendered)


def _coerce_value(value: Any) -> Any:
    if isinstance(value, bytes):
        return {
            "type": "bytes",
            "base64": base64.b64encode(value).decode("ascii"),
        }
    return value


def result_rows_to_dicts(
    query_result: QueryResult,
    metadata: list[FieldMetadata],
) -> list[dict[str, Any]]:
    columns = display_columns(query_result.columns, metadata)
    return [
        {columns[index]: _coerce_value(value) for index, value in enumerate(row)}
        for row in query_result.rows
    ]
