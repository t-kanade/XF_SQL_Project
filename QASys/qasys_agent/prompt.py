"""Prompt construction and model-response parsing."""

from __future__ import annotations

import json
import re
from pathlib import Path


BUSINESS_RULES = """
# Business mapping rules
- Database dialect is SQLite.
- `t_plan_basic.plan_id` is the primary plan key.
- Prefer `t_plan_basic b` as the anchor for unit-name filters.
- Most detail tables join to plans by `plan_id`.
- Unit names should usually filter `b.unit_name LIKE '%关键词%'`.
- Use `t_field_metadata.field_nickname` as the authoritative Chinese alias source.
- 预案/预案编号/单位名称/站级: `t_plan_basic`.
- 单位信息/地址/联系人/建筑/面积/性质/周边/行驶路线: `t_unit_basic_info`.
- 消防设施/报警/喷淋/广播/防排烟/消火栓/楼梯/安全出口: `t_fire_facility_summary`.
- 水源/消防水池/室外水源/补给方式/水源位置: `t_water_source`.
- 消防泵/水泵接合器/扬程/流量: `t_fire_pump`.
- 重点部位/危险性/使用性质: `t_key_part`.
- 重点提示: `t_key_prompt`.
- 图片/平面图/照片/图片路径: `t_image_asset`.
- 风险/风险评估: `t_risk_assessment`.
- 措施/处置措施/处置对策/灭火措施: `t_disposal_measure`.
- 灾情/灾情假设/场景: `t_disaster_scenario`.
- 通信/联络: `t_communication`.
- 力量/调派/作战单位/车辆/任务分工: `t_force_deployment`.
- "常见" usually means aggregation with COUNT, GROUP BY, ORDER BY COUNT(*) DESC.
""".strip()


class ResponseParseError(RuntimeError):
    """Raised when the model response does not contain a usable SQL query."""


def load_reference_context(project_root: Path, *, max_chars: int = 16000) -> str:
    candidates = [
        project_root / "translate-nl-to-sql" / "references" / "sqlbase-schema.md",
        project_root / "references" / "sqlbase-schema.md",
    ]
    for path in candidates:
        if path.exists():
            return path.read_text(encoding="utf-8")[:max_chars]
    return ""


def build_generation_messages(
    *,
    question: str,
    schema_context: str,
    reference_context: str,
    default_limit: int,
) -> list[dict[str, str]]:
    system_prompt = f"""
You are a SQL generator for a fire emergency plan SQLite database.

Return ONLY a compact JSON object in this exact shape:
{{"sql":"SELECT ..."}}

Hard rules:
- Generate exactly one read-only SELECT query. Do not generate INSERT, UPDATE, DELETE, DROP, ALTER, CREATE, PRAGMA, ATTACH, DETACH, VACUUM, or multiple statements.
- Prefer simple SELECT queries; avoid CTEs unless they make the query much clearer.
- Every selected output expression must have a Chinese alias with `AS "中文名"`.
- Use aliases from `t_field_metadata.field_nickname` whenever possible.
- Use SQLite syntax.
- Use LIKE '%关键词%' for fuzzy Chinese text matching.
- Do not add a LIMIT unless the user explicitly asks for a smaller or exact number; the application will cap results to {default_limit} rows.
- If no schema field can answer the question, return a SELECT with one Chinese alias named "提示" explaining the limitation.

{BUSINESS_RULES}

Dynamic schema and metadata:
{schema_context}
""".strip()
    if reference_context:
        system_prompt += f"\n\nAdditional project skill reference:\n{reference_context}"

    return [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": question},
    ]


def build_repair_messages(
    *,
    question: str,
    schema_context: str,
    previous_sql: str,
    error: str,
    default_limit: int,
) -> list[dict[str, str]]:
    system_prompt = f"""
You repair SQLite SELECT queries for a fire emergency plan database.

Return ONLY a compact JSON object in this exact shape:
{{"sql":"SELECT ..."}}

Rules:
- Repair the SQL so it is one read-only SELECT statement.
- Every selected output expression must have a Chinese alias with `AS "中文名"`.
- Use SQLite syntax and existing tables/columns only.
- Do not add a LIMIT unless the user explicitly asks for one; the application caps results to {default_limit} rows.

Dynamic schema and metadata:
{schema_context}
""".strip()
    user_prompt = f"""
Original user question:
{question}

Previous SQL:
{previous_sql}

SQLite or safety error:
{error}
""".strip()
    return [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]


def extract_sql(model_response: str) -> str:
    text = model_response.strip()

    try:
        payload = json.loads(text)
        sql = payload.get("sql")
        if isinstance(sql, str) and sql.strip():
            return sql.strip()
    except json.JSONDecodeError:
        pass

    fenced = re.search(r"```(?:json|sql)?\s*(.*?)```", text, flags=re.DOTALL | re.I)
    if fenced:
        inner = fenced.group(1).strip()
        if inner.lower().startswith("select") or inner.lower().startswith("with"):
            return inner
        try:
            payload = json.loads(inner)
            sql = payload.get("sql")
            if isinstance(sql, str) and sql.strip():
                return sql.strip()
        except json.JSONDecodeError:
            pass

    match = re.search(r'"sql"\s*:\s*"(?P<sql>(?:[^"\\]|\\.)*)"', text, flags=re.DOTALL)
    if match:
        return json.loads(f'"{match.group("sql")}"').strip()

    if text.lower().startswith("select") or text.lower().startswith("with"):
        return text

    raise ResponseParseError("Model response did not contain a SQL query")
