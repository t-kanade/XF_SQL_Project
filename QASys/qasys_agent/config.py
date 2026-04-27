"""Configuration loading for the QASys command-line agent."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


class ConfigError(RuntimeError):
    """Raised when required configuration is missing or invalid."""


PROJECT_ROOT = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class Settings:
    project_root: Path
    database_path: Path
    history_dir: Path
    kimi_api_key: str
    kimi_base_url: str
    kimi_model: str
    default_limit: int
    request_timeout: int


def load_dotenv(path: Path) -> dict[str, str]:
    """Load a minimal .env file without requiring third-party packages."""
    values: dict[str, str] = {}
    if not path.exists():
        return values

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        values[key] = value
    return values


def _get_env(name: str, dotenv_values: dict[str, str], default: str | None = None) -> str:
    return os.environ.get(name) or dotenv_values.get(name) or (default or "")


def _resolve_path(value: str, *, base: Path) -> Path:
    path = Path(value).expanduser()
    if not path.is_absolute():
        path = base / path
    return path.resolve()


def load_settings(
    *,
    database_path_override: str | None = None,
    limit_override: int | None = None,
) -> Settings:
    dotenv_values = load_dotenv(PROJECT_ROOT / ".env")

    database_value = database_path_override or _get_env(
        "DATABASE_PATH", dotenv_values, "sqlbase.db"
    )
    history_value = _get_env("SEARCH_HISTORY_DIR", dotenv_values, "SearchHistory")
    base_url = _get_env("KIMI_BASE_URL", dotenv_values, "https://api.moonshot.cn/v1")
    model = _get_env("KIMI_MODEL", dotenv_values, "kimi-k2-thinking")
    api_key = _get_env("KIMI_API_KEY", dotenv_values)
    timeout_raw = _get_env("KIMI_REQUEST_TIMEOUT", dotenv_values, "60")
    limit_raw = str(limit_override) if limit_override is not None else _get_env(
        "DEFAULT_LIMIT", dotenv_values, "50"
    )

    try:
        default_limit = int(limit_raw)
    except ValueError as exc:
        raise ConfigError("DEFAULT_LIMIT must be an integer") from exc
    if default_limit < 1:
        raise ConfigError("DEFAULT_LIMIT must be greater than 0")

    try:
        request_timeout = int(timeout_raw)
    except ValueError as exc:
        raise ConfigError("KIMI_REQUEST_TIMEOUT must be an integer") from exc
    if request_timeout < 1:
        raise ConfigError("KIMI_REQUEST_TIMEOUT must be greater than 0")

    database_path = _resolve_path(database_value, base=PROJECT_ROOT)
    history_dir = _resolve_path(history_value, base=PROJECT_ROOT)

    if not database_path.exists():
        raise ConfigError(f"Database does not exist: {database_path}")

    return Settings(
        project_root=PROJECT_ROOT,
        database_path=database_path,
        history_dir=history_dir,
        kimi_api_key=api_key,
        kimi_base_url=base_url.rstrip("/"),
        kimi_model=model,
        default_limit=default_limit,
        request_timeout=request_timeout,
    )
