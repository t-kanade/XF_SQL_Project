"""Pure local parser for the fixed rescue-plan Markdown template."""

from __future__ import annotations

import re
from typing import Any, Dict, List, Mapping, Optional, Sequence

from .html_tables import extract_html_tables, parse_html_table_rows
from .text_utils import (
    clean_text,
    extract_prefixed_value,
    first_match,
    infer_plan_id,
    infer_station_level,
    infer_unit_name,
    label_key,
    row_value_after,
    strip_inline_markdown,
)


def parse_force_deployment_local(force_text: str) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    stage: Optional[str] = None
    current_unit: Optional[str] = None
    current_task: Optional[str] = None

    for raw_line in force_text.splitlines():
        line = clean_text(raw_line)
        if not line:
            continue

        if "初战力量编成" in line:
            stage = "初战"
            current_unit = None
            current_task = None
            continue
        if "增援力量编成" in line:
            stage = "增援"
            current_unit = None
            current_task = None
            continue

        row_match = re.match(r"row\s+\d+\s*:\s*(.+)", line)
        if not row_match:
            continue
        content = row_match.group(1).strip()
        if any(
            marker in content
            for marker in (
                "参战力量",
                "增援力量 / 作战单位",
                "调集车辆",
                "部署图",
                "审核意见",
                "[image:",
            )
        ):
            continue

        cells = [cell.strip() for cell in content.split(" | ") if cell.strip()]
        if not cells or stage is None:
            continue

        unit: Optional[str]
        vehicle: Optional[str]
        task: Optional[str]
        if len(cells) >= 3:
            unit, vehicle, task = cells[0], cells[1], " | ".join(cells[2:])
            current_unit = unit
            current_task = task
        elif len(cells) == 2:
            unit = current_unit
            vehicle, task = cells[0], cells[1]
            current_task = task
        else:
            unit = current_unit
            vehicle = cells[0]
            task = current_task

        if not unit or not vehicle:
            continue
        rows.append(
            {
                "stage": stage,
                "force_unit": unit,
                "vehicle": vehicle,
                "task": task,
            }
        )

    return rows


def parse_top_table_local(content: str, table_rows: Sequence[Sequence[str]]) -> Dict[str, Any]:
    header = strip_inline_markdown(content.split("<table", 1)[0])
    plan_id = infer_plan_id(content)
    unit_name_hint = infer_unit_name(content)
    station_level = infer_station_level(content)

    payload: Dict[str, Any] = {
        "t_plan_basic": {
            "plan_id": plan_id,
            "plan_no": plan_id,
            "station_level": station_level,
            "unit_name": unit_name_hint,
        },
        "t_plan_document": {
            "plan_id": plan_id,
            "compilation_unit": first_match(r"编制单位\s*[：:]\s*([^\n<]+)", header),
            "revision_time": first_match(r"修订时间\s*[：:]\s*([^\n<]+)", header),
            "drafter": first_match(r"制定人\s*[：:]\s*([^\n<]+)", header),
            "reviewer": first_match(r"审核人\s*[：:]\s*([^\n<]+)", header),
        },
        "t_unit_basic_info": {"plan_id": plan_id},
        "t_fire_facility_summary": {"plan_id": plan_id},
        "t_water_source": [],
        "t_fire_pump": [],
        "t_key_part": [],
        "t_key_prompt": {"plan_id": plan_id},
    }

    unit = payload["t_unit_basic_info"]
    facility = payload["t_fire_facility_summary"]

    for index, row in enumerate(table_rows):
        row_text = " | ".join(row)
        if "单位基本情况" in row_text and "单位名称" in row_text:
            unit["unit_name"] = row_value_after(row, "单位名称")
            payload["t_plan_basic"]["unit_name"] = unit["unit_name"] or unit_name_hint
            unit["unit_address"] = row_value_after(row, "单位地址")
            contact = row_value_after(row, "联系电话")
            unit["unit_contact"] = contact
            unit["contact_phone"] = contact
        elif row and label_key(row[0]) == "人员总数":
            unit["staff_total"] = row_value_after(row, "人员总数")
            unit["building_height"] = row_value_after(row, "建筑高度")
            unit["building_floors"] = row_value_after(row, "层数")
        elif row and label_key(row[0]) == "建筑结构":
            unit["building_structure"] = row_value_after(row, "建筑结构")
            unit["land_area"] = row_value_after(row, "占地面积")
            unit["total_building_area"] = row_value_after(row, "总建筑面积")
            unit["main_property"] = row_value_after(row, "主要使用性质") or row_value_after(row, "主要性质")
        elif row and label_key(row[0]) == "毗邻建筑":
            for cell in row[1:]:
                text = clean_text(cell) or ""
                if text.startswith("东"):
                    unit["neighbor_east"] = re.sub(r"^东\s*[：:]\s*", "", text)
                elif text.startswith("南"):
                    unit["neighbor_south"] = re.sub(r"^南\s*[：:]\s*", "", text)
                elif text.startswith("西"):
                    unit["neighbor_west"] = re.sub(r"^西\s*[：:]\s*", "", text)
                elif text.startswith("北"):
                    unit["neighbor_north"] = re.sub(r"^北\s*[：:]\s*", "", text)
        elif row and "辖区中队行驶路线及时间" in row[0]:
            unit["jurisdiction_route_time"] = row[1] if len(row) > 1 else None
        elif "消防控制室" in row_text and "位置" in row_text:
            facility["fire_control_room_location"] = row[-1] if row else None
        elif row and "消防水池数量" in row_text:
            payload["t_water_source"].append(
                {
                    "plan_id": plan_id,
                    "source_type": "消防水池",
                    "quantity": row_value_after(row, "消防水池数量"),
                    "location": row_value_after(row, "位置"),
                    "capacity": row_value_after(row, "总容量"),
                    "supply_method": row_value_after(row, "补给方式"),
                    "remark": None,
                }
            )
        elif row and "室外其他水源" in row_text:
            payload["t_water_source"].append(
                {
                    "plan_id": plan_id,
                    "source_type": "室外其他水源",
                    "quantity": row_value_after(row, "室外其他水源"),
                    "location": row_value_after(row, "位置"),
                    "capacity": None,
                    "supply_method": None,
                    "remark": None,
                }
            )
        elif row and "自动报警" in row_text:
            facility["auto_alarm_system"] = row_value_after(row, "自动报警系统")
            facility["auto_sprinkler_system"] = row_value_after(row, "自动喷水系统")
            facility["emergency_broadcast_system"] = row_value_after(row, "应急广播系统")
            facility["smoke_control_system"] = row_value_after(row, "防排烟系统")
        elif row and "室外消火栓数量" in row_text:
            facility["outdoor_hydrant_count"] = row_value_after(row, "室外消火栓数量")
            facility["outdoor_hydrant_locations"] = row_value_after(row, "室外消火栓位置分布")
        elif row and ("消火栓泵" in row_text or "喷淋泵" in row_text):
            pump_type = row[1] if row and row[0] == "消防泵" and len(row) > 1 else row[0]
            pump_cells = row[2:] if row and row[0] == "消防泵" else row[1:]
            payload["t_fire_pump"].append(
                {
                    "plan_id": plan_id,
                    "pump_type": pump_type,
                    "quantity": extract_prefixed_value(pump_cells, "数量"),
                    "lift": extract_prefixed_value(pump_cells, "扬程"),
                    "flow": extract_prefixed_value(pump_cells, "流量"),
                    "adapter_quantity": extract_prefixed_value(pump_cells[-2:], "数量"),
                    "adapter_location": extract_prefixed_value(pump_cells, "位置"),
                    "remark": None,
                }
            )
        elif row and "消防电梯" in row_text:
            facility["fire_elevator_info"] = row_value_after(row, "消防电梯数量及位置")
            facility["evacuation_stair_info"] = row_value_after(row, "疏散楼梯数量及位置")
            facility["safety_exit_info"] = row_value_after(row, "安全出口数量及位置")
        elif row and "室内消火栓数量" in row_text:
            facility["indoor_hydrant_count"] = row_value_after(row, "室内消火栓数量")
            facility["standard_floor_indoor_hydrant_info"] = row_value_after(
                row, "标准层室内消火栓数量及位置"
            )
        elif row and "重点部位情况" in row[0]:
            part_no = len(payload["t_key_part"]) + 1
            next_row = table_rows[index + 1] if index + 1 < len(table_rows) else []
            payload["t_key_part"].append(
                {
                    "plan_id": plan_id,
                    "part_no": part_no,
                    "part_name": row_value_after(row, "重点部位名称"),
                    "location": row_value_after(row, "重点部位所在位置"),
                    "building_structure": row_value_after(row, "建筑结构"),
                    "use_property": row_value_after(row, "使用性质"),
                    "floor_height": row_value_after(row, "建筑层高"),
                    "main_risk": row_value_after(next_row, "主要危险性"),
                }
            )
        elif row and "重点" in row[0] and "提示" in row[0]:
            payload["t_key_prompt"]["prompt_content"] = row[1] if len(row) > 1 else None

    return payload


def parse_auxiliary_table_local(table_rows: Sequence[Sequence[str]], plan_id: Optional[str]) -> Dict[str, Any]:
    payload: Dict[str, Any] = {
        "t_risk_assessment": [],
        "t_disposal_measure": [],
        "t_disaster_scenario": [],
        "t_communication": [],
    }
    for index, row in enumerate(table_rows):
        title = clean_text(" ".join(row)) or ""
        next_row = table_rows[index + 1] if index + 1 < len(table_rows) else []
        next_text = clean_text(" ".join(next_row)) or None
        if not next_text:
            continue
        if title == "风险评估":
            payload["t_risk_assessment"].append(
                {"plan_id": plan_id, "risk_no": 1, "risk_content": next_text}
            )
        elif title == "处置对策":
            payload["t_disposal_measure"].append(
                {
                    "plan_id": plan_id,
                    "measure_type": "处置对策",
                    "measure_no": 1,
                    "measure_content": next_text,
                    "remark": None,
                }
            )
        elif title.startswith("灾情假设"):
            payload["t_disaster_scenario"].append(
                {
                    "plan_id": plan_id,
                    "scenario_no": len(payload["t_disaster_scenario"]) + 1,
                    "scenario_name": title,
                    "scenario_content": next_text,
                }
            )
        elif title == "现场通信":
            payload["t_communication"].append(
                {
                    "plan_id": plan_id,
                    "communication_no": 1,
                    "communication_content": next_text,
                }
            )
    return payload


def parse_local_payload(context: Mapping[str, Any]) -> Dict[str, Any]:
    content = str(context.get("markdown", ""))
    tables = extract_html_tables(content)
    snippets = context.get("snippets", {})
    force_text = str(snippets.get("force", "")) if isinstance(snippets, Mapping) else ""
    payload: Dict[str, Any] = {
        "t_image_asset": context.get("images", []),
        "t_force_deployment": parse_force_deployment_local(force_text),
    }
    if tables:
        top_payload = parse_top_table_local(content, parse_html_table_rows(tables[0]))
        payload.update(top_payload)
        plan_id = top_payload.get("t_plan_basic", {}).get("plan_id") or context.get("plan_id_hint")
        if len(tables) > 1:
            payload.update(parse_auxiliary_table_local(parse_html_table_rows(tables[1]), plan_id))
    return payload
