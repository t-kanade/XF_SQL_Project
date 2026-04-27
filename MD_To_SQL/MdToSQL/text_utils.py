"""Text cleanup and small extraction helpers."""

from __future__ import annotations

import html
import re
from typing import Any, Optional, Sequence


def clean_text(value: Any) -> Optional[str]:
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return str(value)
    text = html.unescape(str(value))
    text = re.sub(r"<br\s*/?>", "\n", text, flags=re.IGNORECASE)
    text = re.sub(r"<[^>]+>", "", text)
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t\u3000]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = text.strip()
    return text or None


def strip_inline_markdown(text: str) -> str:
    return re.sub(r"[*_`]+", "", text)


def infer_with_regex(pattern: str, text: str) -> Optional[str]:
    match = re.search(pattern, text, flags=re.IGNORECASE)
    if not match:
        return None
    return clean_text(match.group(1))


def infer_plan_id(content: str) -> Optional[str]:
    plain = strip_inline_markdown(content)
    return infer_with_regex(r"编号\s*[：:]\s*([A-Za-z0-9][A-Za-z0-9\s_-]*\d+)", plain)


def infer_unit_name(content: str) -> Optional[str]:
    plain = strip_inline_markdown(content)
    return infer_with_regex(r"单位名称\s*[：:]\s*([^\n<]+)", plain)


def infer_station_level(content: str) -> Optional[str]:
    plain = strip_inline_markdown(content)
    return infer_with_regex(r"站级\s*[：:]\s*([^）)\n<]+)", plain)


def label_key(value: Any) -> str:
    text = clean_text(value) or ""
    return re.sub(r"[\s/：:]+", "", text)


def row_value_after(row: Sequence[str], label: str) -> Optional[str]:
    target = label_key(label)
    for index, cell in enumerate(row[:-1]):
        if target and target in label_key(cell):
            return clean_text(row[index + 1])
    return None


def extract_prefixed_value(row: Sequence[str], prefix: str) -> Optional[str]:
    target = label_key(prefix)
    for cell in row:
        normalized = label_key(cell)
        if normalized.startswith(target):
            value = re.sub(rf"^\s*{re.escape(prefix)}\s*[：:]\s*", "", cell).strip()
            if value != cell:
                return clean_text(value)
    return None


def first_match(pattern: str, text: str) -> Optional[str]:
    match = re.search(pattern, text)
    if not match:
        return None
    return clean_text(match.group(1))
