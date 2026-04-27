"""Normalize parsed values to the SQLite schema."""

from __future__ import annotations

import datetime as dt
import re
from typing import Any, Dict, List, Mapping, Tuple

from .constants import (
    DATE_FIELDS,
    INTEGER_FIELDS,
    ONE_TO_MANY_TABLES,
    ONE_TO_ONE_TABLES,
    PHONE_FIELDS,
    REAL_FIELDS,
    TABLE_COLUMNS,
    YES_NO_FIELDS,
)
from .text_utils import clean_text


def to_number(value: Any, *, area: bool = False) -> Any:
    if value is None:
        return None
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, (int, float)):
        return value

    text = clean_text(value)
    if text is None:
        return None
    if text in {"无", "没有", "不涉及", "暂无"}:
        return 0
    number_match = re.search(r"-?\d+(?:\.\d+)?", text)
    if not number_match:
        return text
    number: float = float(number_match.group(0))
    if area and "万" in text:
        number *= 10000
    if number.is_integer():
        return int(number)
    return number


def to_int(value: Any) -> Any:
    number = to_number(value)
    if isinstance(number, float):
        return int(number)
    return number


def to_date(value: Any) -> Any:
    text = clean_text(value)
    if text is None:
        return None
    match = re.search(r"(\d{4})\D+(\d{1,2})\D+(\d{1,2})", text)
    if not match:
        return text
    year, month, day = (int(part) for part in match.groups())
    try:
        return dt.date(year, month, day).isoformat()
    except ValueError:
        return text


def to_phone(value: Any) -> Any:
    text = clean_text(value)
    if text is None:
        return None
    mobiles = re.findall(r"1[3-9]\d{9}", text)
    if mobiles:
        return ",".join(mobiles)
    digits = re.sub(r"\D+", "", text)
    return digits or text


def to_yes_no(value: Any) -> Any:
    text = clean_text(value)
    if text is None:
        return None
    if "√" in text or "有" in text:
        if "无（√" in text or "无(√" in text:
            return "无"
        return "有"
    if "无" in text:
        return "无"
    return text


def normalize_plan_id(value: Any) -> str | None:
    text = clean_text(value)
    if text is None:
        return None
    return re.sub(r"\s+", " ", text).strip()


def normalize_value(table: str, field: str, value: Any) -> Any:
    if (table, field) in DATE_FIELDS:
        return to_date(value)
    if (table, field) in PHONE_FIELDS:
        return to_phone(value)
    if (table, field) in INTEGER_FIELDS:
        return to_int(value)
    if (table, field) in REAL_FIELDS:
        return to_number(value, area=field in {"land_area", "total_building_area"})
    if (table, field) in YES_NO_FIELDS:
        return to_yes_no(value)
    if field == "plan_id":
        return normalize_plan_id(value)
    return clean_text(value)


def as_row(value: Any) -> Dict[str, Any]:
    if isinstance(value, Mapping):
        return dict(value)
    if isinstance(value, list) and value and isinstance(value[0], Mapping):
        return dict(value[0])
    return {}


def as_rows(value: Any) -> List[Dict[str, Any]]:
    if isinstance(value, list):
        return [dict(item) for item in value if isinstance(item, Mapping)]
    if isinstance(value, Mapping):
        return [dict(value)]
    return []


def normalize_row(
    table: str,
    row: Mapping[str, Any],
    plan_id: str,
) -> Dict[str, Any]:
    normalized: Dict[str, Any] = {}
    for field in TABLE_COLUMNS[table]:
        if field == "id":
            continue
        value = row.get(field)
        if field == "plan_id" and value in (None, ""):
            value = plan_id
        normalized[field] = normalize_value(table, field, value)
    return normalized


def postprocess_normalized_data(data: Dict[str, Any], plan_id: str) -> Dict[str, Any]:
    risk_parts: List[str] = []
    for row in data.get("t_risk_assessment", []):
        content = clean_text(row.get("risk_content"))
        if content:
            risk_parts.append(content.strip(" \n\t/;；,，。"))
    if risk_parts:
        data["t_risk_assessment"] = [
            {
                "plan_id": plan_id,
                "risk_no": 1,
                "risk_content": "\n".join(risk_parts),
            }
        ]
    else:
        data["t_risk_assessment"] = []

    disposal_parts: List[str] = []
    for row in data.get("t_disposal_measure", []):
        content = clean_text(row.get("measure_content"))
        remark = clean_text(row.get("remark"))

        if content:
            disposal_parts.append(content.strip(" \n\t/;；,，。"))
        if remark:
            remark_text = remark.strip(" \n\t/;；,，。")
            if remark_text and "特别警示" not in remark_text:
                remark_text = f"特别警示：{remark_text}"
            disposal_parts.append(remark_text)

    if disposal_parts:
        data["t_disposal_measure"] = [
            {
                "plan_id": plan_id,
                "measure_type": "处置对策",
                "measure_no": 1,
                "measure_content": "\n".join(part for part in disposal_parts if part),
                "remark": None,
            }
        ]
    else:
        data["t_disposal_measure"] = []

    communication_parts: List[str] = []
    for row in data.get("t_communication", []):
        content = clean_text(row.get("communication_content"))
        if content:
            communication_parts.append(content.strip(" \n\t/;；,，。"))
    if communication_parts:
        data["t_communication"] = [
            {
                "plan_id": plan_id,
                "communication_no": 1,
                "communication_content": "\n".join(communication_parts),
            }
        ]
    else:
        data["t_communication"] = []
    return data


def remove_phone_from_contact(row: Dict[str, Any]) -> None:
    contact = row.get("unit_contact")
    phone = row.get("contact_phone")
    if phone is None and contact:
        inferred_phone = to_phone(contact)
        if inferred_phone != contact:
            row["contact_phone"] = inferred_phone
            phone = inferred_phone
    if contact and phone:
        contact_text = str(contact)
        for part in str(phone).split(","):
            contact_text = contact_text.replace(part, "")
        contact_text = re.sub(r"\d+", "", contact_text).strip()
        row["unit_contact"] = contact_text or contact


def normalize_payload(
    payload: Mapping[str, Any],
    context: Mapping[str, Any],
) -> Tuple[str, Dict[str, Any]]:
    plan_basic = as_row(payload.get("t_plan_basic"))
    if not plan_basic:
        plan_basic = {}
    plan_id = normalize_plan_id(
        plan_basic.get("plan_id") or plan_basic.get("plan_no") or context.get("plan_id_hint")
    )
    if not plan_id:
        raise ValueError("Cannot determine plan_id from Markdown.")

    if not plan_basic.get("plan_id"):
        plan_basic["plan_id"] = plan_id
    if not plan_basic.get("plan_no"):
        plan_basic["plan_no"] = plan_id
    if context.get("station_level_hint") and not plan_basic.get("station_level"):
        plan_basic["station_level"] = context["station_level_hint"]
    if context.get("unit_name_hint") and not plan_basic.get("unit_name"):
        plan_basic["unit_name"] = context["unit_name_hint"]

    normalized: Dict[str, Any] = {}
    normalized["t_plan_basic"] = normalize_row("t_plan_basic", plan_basic, plan_id)

    for table in ONE_TO_ONE_TABLES:
        if table == "t_plan_basic":
            continue
        row = as_row(payload.get(table))
        row.setdefault("plan_id", plan_id)
        normalized[table] = normalize_row(table, row, plan_id)

    unit_row = normalized["t_unit_basic_info"]
    if normalized["t_plan_basic"].get("unit_name") and not unit_row.get("unit_name"):
        unit_row["unit_name"] = normalized["t_plan_basic"]["unit_name"]
    remove_phone_from_contact(unit_row)

    for table in ONE_TO_MANY_TABLES:
        rows = as_rows(payload.get(table))
        if table == "t_image_asset" and not rows:
            rows = list(context.get("images", []))
        normalized[table] = [normalize_row(table, row, plan_id) for row in rows]

    normalized = postprocess_normalized_data(normalized, plan_id)
    return plan_id, normalized
