"""Search history persistence."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def append_history(history_dir: Path, entry: dict[str, Any]) -> Path:
    history_dir.mkdir(parents=True, exist_ok=True)
    path = history_dir / "search_history.jsonl"
    payload = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        **entry,
    }
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=False) + "\n")
    return path
