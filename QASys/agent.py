#!/usr/bin/env python3
"""Command-line entry point for the QASys natural-language SQL agent."""

from __future__ import annotations

import argparse
import json
import sys

from qasys_agent.config import ConfigError, load_settings
from qasys_agent.runner import AgentError, run_healthcheck, run_question


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Ask natural-language questions against the fire-plan SQLite database."
    )
    parser.add_argument(
        "question",
        nargs="*",
        help='Natural-language question, for example: "查询常州工学院新北校区的水源信息"',
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Maximum number of result rows to return. Defaults to DEFAULT_LIMIT in .env.",
    )
    parser.add_argument(
        "--db",
        dest="database_path",
        default=None,
        help="Override the SQLite database path.",
    )
    parser.add_argument(
        "--no-retry",
        action="store_true",
        help="Disable the single automatic SQL repair retry.",
    )
    parser.add_argument(
        "--healthcheck",
        action="store_true",
        help="Check local configuration and database access without calling Kimi.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        settings = load_settings(
            database_path_override=args.database_path,
            limit_override=args.limit,
        )
        if args.healthcheck:
            payload = run_healthcheck(settings)
        else:
            question = " ".join(args.question).strip()
            if not question:
                parser.error("question is required unless --healthcheck is used")
            payload = run_question(
                settings=settings,
                question=question,
                retry=not args.no_retry,
            )
    except (ConfigError, AgentError) as exc:
        payload = {"ok": False, "error": str(exc)}
        print(json.dumps(payload, ensure_ascii=False, indent=2), file=sys.stderr)
        return 1

    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if payload.get("ok", True) else 1


if __name__ == "__main__":
    raise SystemExit(main())
