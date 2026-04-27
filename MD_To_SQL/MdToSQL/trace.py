"""Write trace JSON files for parsed plans."""

from __future__ import annotations

import datetime as dt
import json
import re
from pathlib import Path
from typing import Any, Mapping


def safe_plan_filename(plan_id: str) -> str:
    text = re.sub(r"\s+", "_", plan_id.strip())
    text = re.sub(r"[^A-Za-z0-9_\-\u4e00-\u9fff]+", "_", text)
    return text.strip("_") or "unknown_plan"


def write_trace_json(
    json_dir: Path,
    plan_id: str,
    markdown_path: Path,
    data: Mapping[str, Any],
) -> Path:
    json_dir.mkdir(parents=True, exist_ok=True)
    output_path = json_dir / f"{safe_plan_filename(plan_id)}.json"
    payload = {
        "plan_id": plan_id,
        "source_markdown": str(markdown_path),
        "parser": "fixed_template_local",
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "data": data,
    }
    output_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return output_path
