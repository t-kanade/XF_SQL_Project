"""SELECT-only SQL validation for model-generated SQLite."""

from __future__ import annotations

import re


class SQLSafetyError(RuntimeError):
    """Raised when SQL is not safe to execute."""


FORBIDDEN_TOKENS = {
    "alter",
    "analyze",
    "attach",
    "begin",
    "commit",
    "create",
    "delete",
    "detach",
    "drop",
    "end",
    "grant",
    "insert",
    "load_extension",
    "pragma",
    "reindex",
    "release",
    "replace",
    "revoke",
    "rollback",
    "savepoint",
    "truncate",
    "update",
    "vacuum",
}

TOKEN_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


def _strip_comments(sql: str) -> str:
    result: list[str] = []
    index = 0
    quote: str | None = None

    while index < len(sql):
        char = sql[index]
        next_char = sql[index + 1] if index + 1 < len(sql) else ""

        if quote:
            result.append(char)
            if char == quote:
                if next_char == quote:
                    result.append(next_char)
                    index += 2
                    continue
                quote = None
            index += 1
            continue

        if char in {"'", '"', "`"}:
            quote = char
            result.append(char)
            index += 1
            continue

        if char == "-" and next_char == "-":
            while index < len(sql) and sql[index] not in "\r\n":
                index += 1
            result.append(" ")
            continue

        if char == "/" and next_char == "*":
            index += 2
            while index + 1 < len(sql) and not (sql[index] == "*" and sql[index + 1] == "/"):
                index += 1
            index += 2
            result.append(" ")
            continue

        result.append(char)
        index += 1

    return "".join(result)


def _split_statements(sql: str) -> list[str]:
    statements: list[str] = []
    start = 0
    index = 0
    quote: str | None = None

    while index < len(sql):
        char = sql[index]
        next_char = sql[index + 1] if index + 1 < len(sql) else ""

        if quote:
            if char == quote:
                if next_char == quote:
                    index += 2
                    continue
                quote = None
            index += 1
            continue

        if char in {"'", '"', "`"}:
            quote = char
            index += 1
            continue

        if char == ";":
            statements.append(sql[start:index].strip())
            start = index + 1
        index += 1

    tail = sql[start:].strip()
    if tail:
        statements.append(tail)
    return [statement for statement in statements if statement]


def _tokens(sql: str) -> list[str]:
    scrubbed: list[str] = []
    index = 0
    quote: str | None = None

    while index < len(sql):
        char = sql[index]
        next_char = sql[index + 1] if index + 1 < len(sql) else ""

        if quote:
            if char == quote:
                if next_char == quote:
                    index += 2
                    continue
                quote = None
            index += 1
            continue

        if char in {"'", '"', "`"}:
            quote = char
            scrubbed.append(" ")
            index += 1
            continue

        scrubbed.append(char)
        index += 1

    return [match.group(0).lower() for match in TOKEN_RE.finditer("".join(scrubbed))]


def normalize_select_sql(sql: str) -> str:
    if "\x00" in sql:
        raise SQLSafetyError("SQL contains a NUL byte")

    stripped = _strip_comments(sql).strip()
    if not stripped:
        raise SQLSafetyError("SQL is empty")

    statements = _split_statements(stripped)
    if len(statements) != 1:
        raise SQLSafetyError("SQL must contain exactly one statement")

    statement = statements[0].strip().rstrip(";").strip()
    tokens = _tokens(statement)
    if not tokens:
        raise SQLSafetyError("SQL contains no tokens")

    if tokens[0] not in {"select", "with"}:
        raise SQLSafetyError("Only SELECT statements are allowed")

    forbidden = sorted(set(tokens) & FORBIDDEN_TOKENS)
    if forbidden:
        raise SQLSafetyError(f"Forbidden SQL token(s): {', '.join(forbidden)}")

    return statement
