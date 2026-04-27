"""High-level orchestration for the QASys agent."""

from __future__ import annotations

import sqlite3
from typing import Any

from qasys_agent.config import Settings
from qasys_agent.db import SQLiteDatabase, render_schema_context
from qasys_agent.history import append_history
from qasys_agent.kimi_client import KimiClient, KimiError
from qasys_agent.output import result_rows_to_dicts
from qasys_agent.prompt import (
    ResponseParseError,
    build_generation_messages,
    build_repair_messages,
    extract_sql,
    load_reference_context,
)
from qasys_agent.sql_guard import SQLSafetyError, normalize_select_sql


class AgentError(RuntimeError):
    """Raised for user-facing agent failures."""


def _prepare_context(database: SQLiteDatabase) -> tuple[str, Any]:
    schema = database.inspect_schema()
    metadata = database.load_field_metadata()
    schema_context = render_schema_context(schema, metadata)
    return schema_context, metadata


def _generate_sql(
    *,
    client: KimiClient,
    messages: list[dict[str, str]],
) -> str:
    response = client.chat(messages)
    return extract_sql(response)


def _try_query(
    *,
    database: SQLiteDatabase,
    sql: str,
    limit: int,
) -> Any:
    safe_sql = normalize_select_sql(sql)
    database.explain(safe_sql)
    return safe_sql, database.execute_select(safe_sql, limit=limit)


def run_question(
    *,
    settings: Settings,
    question: str,
    retry: bool = True,
) -> dict[str, Any]:
    database = SQLiteDatabase(settings.database_path)
    schema_context, metadata = _prepare_context(database)
    client = KimiClient(
        api_key=settings.kimi_api_key,
        base_url=settings.kimi_base_url,
        model=settings.kimi_model,
        timeout=settings.request_timeout,
    )

    reference_context = load_reference_context(settings.project_root)
    sql = ""
    retry_used = False

    try:
        messages = build_generation_messages(
            question=question,
            schema_context=schema_context,
            reference_context=reference_context,
            default_limit=settings.default_limit,
        )
        sql = _generate_sql(client=client, messages=messages)
        safe_sql, query_result = _try_query(
            database=database,
            sql=sql,
            limit=settings.default_limit,
        )
    except (KimiError, ResponseParseError) as exc:
        append_history(
            settings.history_dir,
            {
                "question": question,
                "sql": sql,
                "success": False,
                "error": str(exc),
                "retry_used": retry_used,
            },
        )
        raise AgentError(str(exc)) from exc
    except (SQLSafetyError, sqlite3.Error) as exc:
        if not retry:
            append_history(
                settings.history_dir,
                {
                    "question": question,
                    "sql": sql,
                    "success": False,
                    "error": str(exc),
                    "retry_used": retry_used,
                },
            )
            raise AgentError(str(exc)) from exc

        retry_used = True
        try:
            repair_messages = build_repair_messages(
                question=question,
                schema_context=schema_context,
                previous_sql=sql,
                error=str(exc),
                default_limit=settings.default_limit,
            )
            sql = _generate_sql(client=client, messages=repair_messages)
            safe_sql, query_result = _try_query(
                database=database,
                sql=sql,
                limit=settings.default_limit,
            )
        except (KimiError, ResponseParseError, SQLSafetyError, sqlite3.Error) as repair_exc:
            append_history(
                settings.history_dir,
                {
                    "question": question,
                    "sql": sql,
                    "success": False,
                    "error": str(repair_exc),
                    "retry_used": retry_used,
                },
            )
            raise AgentError(str(repair_exc)) from repair_exc

    rows = result_rows_to_dicts(query_result, metadata)
    payload = {
        "ok": True,
        "question": question,
        "sql": safe_sql,
        "row_count": len(rows),
        "truncated": query_result.truncated,
        "retry_used": retry_used,
        "results": rows,
    }
    append_history(
        settings.history_dir,
        {
            "question": question,
            "sql": safe_sql,
            "success": True,
            "row_count": len(rows),
            "truncated": query_result.truncated,
            "retry_used": retry_used,
        },
    )
    return payload


def run_question_events(
    *,
    settings: Settings,
    question: str,
    retry: bool = True,
) -> Any:
    """Yield line-delimited web events while answering a question."""
    database = SQLiteDatabase(settings.database_path)
    sql = ""
    retry_used = False

    try:
        yield {
            "type": "stage",
            "stage": "understanding",
            "message": "正在理解问题",
        }
        schema_context, metadata = _prepare_context(database)
        reference_context = load_reference_context(settings.project_root)
        client = KimiClient(
            api_key=settings.kimi_api_key,
            base_url=settings.kimi_base_url,
            model=settings.kimi_model,
            timeout=settings.request_timeout,
        )

        yield {
            "type": "stage",
            "stage": "generating_sql",
            "message": "正在生成 SQL",
        }
        messages = build_generation_messages(
            question=question,
            schema_context=schema_context,
            reference_context=reference_context,
            default_limit=settings.default_limit,
        )
        sql = _generate_sql(client=client, messages=messages)

        try:
            yield {
                "type": "stage",
                "stage": "validating_sql",
                "message": "正在校验 SQL",
            }
            safe_sql = normalize_select_sql(sql)
            database.explain(safe_sql)
        except (SQLSafetyError, sqlite3.Error) as exc:
            if not retry:
                raise

            retry_used = True
            yield {
                "type": "stage",
                "stage": "repairing_sql",
                "message": "正在修复 SQL",
            }
            repair_messages = build_repair_messages(
                question=question,
                schema_context=schema_context,
                previous_sql=sql,
                error=str(exc),
                default_limit=settings.default_limit,
            )
            sql = _generate_sql(client=client, messages=repair_messages)
            safe_sql = normalize_select_sql(sql)
            database.explain(safe_sql)

        yield {
            "type": "sql",
            "sql": safe_sql,
            "retry_used": retry_used,
        }
        yield {
            "type": "stage",
            "stage": "querying_database",
            "message": "正在查询数据库",
        }
        query_result = database.execute_select(safe_sql, limit=settings.default_limit)
        rows = result_rows_to_dicts(query_result, metadata)

        yield {
            "type": "stage",
            "stage": "rendering_result",
            "message": "正在整理结果",
        }
        payload = {
            "ok": True,
            "question": question,
            "sql": safe_sql,
            "row_count": len(rows),
            "truncated": query_result.truncated,
            "retry_used": retry_used,
            "results": rows,
        }
        append_history(
            settings.history_dir,
            {
                "question": question,
                "sql": safe_sql,
                "success": True,
                "row_count": len(rows),
                "truncated": query_result.truncated,
                "retry_used": retry_used,
            },
        )
        yield {
            "type": "done",
            "payload": payload,
        }
    except (KimiError, ResponseParseError, SQLSafetyError, sqlite3.Error) as exc:
        append_history(
            settings.history_dir,
            {
                "question": question,
                "sql": sql,
                "success": False,
                "error": str(exc),
                "retry_used": retry_used,
            },
        )
        yield {
            "type": "error",
            "message": str(exc),
            "sql": sql,
            "suggestion": "请换一种更具体的说法，或检查问题中提到的单位名称、字段和范围。",
            "retry_used": retry_used,
        }


def run_healthcheck(settings: Settings) -> dict[str, Any]:
    database = SQLiteDatabase(settings.database_path)
    schema = database.inspect_schema()
    metadata = database.load_field_metadata()
    normalize_select_sql('SELECT unit_name AS "单位名称" FROM t_plan_basic')
    database.explain('SELECT unit_name AS "单位名称" FROM t_plan_basic')
    return {
        "ok": True,
        "database_path": str(settings.database_path),
        "kimi_configured": bool(settings.kimi_api_key),
        "kimi_base_url": settings.kimi_base_url,
        "kimi_model": settings.kimi_model,
        "default_limit": settings.default_limit,
        "table_count": len(schema),
        "field_metadata_count": len(metadata),
        "history_dir": str(settings.history_dir),
    }
