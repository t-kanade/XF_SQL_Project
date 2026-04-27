"""Shared table and field definitions."""

from __future__ import annotations

from typing import Dict, Tuple


ONE_TO_ONE_TABLES = (
    "t_plan_basic",
    "t_plan_document",
    "t_unit_basic_info",
    "t_fire_facility_summary",
    "t_key_prompt",
)

ONE_TO_MANY_TABLES = (
    "t_water_source",
    "t_fire_pump",
    "t_key_part",
    "t_image_asset",
    "t_risk_assessment",
    "t_disposal_measure",
    "t_disaster_scenario",
    "t_communication",
    "t_force_deployment",
)

BUSINESS_TABLES = ONE_TO_ONE_TABLES + ONE_TO_MANY_TABLES

TABLE_COLUMNS: Dict[str, Tuple[str, ...]] = {
    "t_plan_basic": ("plan_id", "plan_no", "station_level", "unit_name"),
    "t_plan_document": (
        "plan_id",
        "compilation_unit",
        "revision_time",
        "drafter",
        "reviewer",
    ),
    "t_unit_basic_info": (
        "plan_id",
        "unit_name",
        "unit_address",
        "unit_contact",
        "contact_phone",
        "staff_total",
        "building_height",
        "building_floors",
        "building_structure",
        "land_area",
        "total_building_area",
        "main_property",
        "neighbor_east",
        "neighbor_south",
        "neighbor_west",
        "neighbor_north",
        "jurisdiction_route_time",
    ),
    "t_fire_facility_summary": (
        "plan_id",
        "fire_control_room_location",
        "auto_alarm_system",
        "auto_sprinkler_system",
        "emergency_broadcast_system",
        "smoke_control_system",
        "outdoor_hydrant_count",
        "outdoor_hydrant_locations",
        "fire_elevator_info",
        "evacuation_stair_info",
        "safety_exit_info",
        "indoor_hydrant_count",
        "standard_floor_indoor_hydrant_info",
    ),
    "t_water_source": (
        "id",
        "plan_id",
        "source_type",
        "quantity",
        "location",
        "capacity",
        "supply_method",
        "remark",
    ),
    "t_fire_pump": (
        "id",
        "plan_id",
        "pump_type",
        "quantity",
        "lift",
        "flow",
        "adapter_quantity",
        "adapter_location",
        "remark",
    ),
    "t_key_part": (
        "id",
        "plan_id",
        "part_no",
        "part_name",
        "location",
        "building_structure",
        "use_property",
        "floor_height",
        "main_risk",
    ),
    "t_key_prompt": ("plan_id", "prompt_content"),
    "t_image_asset": (
        "id",
        "plan_id",
        "image_no",
        "image_name",
        "source_path",
        "remark",
    ),
    "t_risk_assessment": ("id", "plan_id", "risk_no", "risk_content"),
    "t_disposal_measure": (
        "id",
        "plan_id",
        "measure_type",
        "measure_no",
        "measure_content",
        "remark",
    ),
    "t_disaster_scenario": (
        "id",
        "plan_id",
        "scenario_no",
        "scenario_name",
        "scenario_content",
    ),
    "t_communication": (
        "id",
        "plan_id",
        "communication_no",
        "communication_content",
    ),
    "t_force_deployment": (
        "id",
        "plan_id",
        "stage",
        "force_unit",
        "vehicle",
        "task",
    ),
}

INTEGER_FIELDS = {
    ("t_unit_basic_info", "staff_total"),
    ("t_fire_facility_summary", "outdoor_hydrant_count"),
    ("t_fire_facility_summary", "indoor_hydrant_count"),
    ("t_water_source", "quantity"),
    ("t_fire_pump", "quantity"),
    ("t_fire_pump", "adapter_quantity"),
    ("t_key_part", "part_no"),
    ("t_image_asset", "image_no"),
    ("t_risk_assessment", "risk_no"),
    ("t_disposal_measure", "measure_no"),
    ("t_disaster_scenario", "scenario_no"),
    ("t_communication", "communication_no"),
}

REAL_FIELDS = {
    ("t_unit_basic_info", "land_area"),
    ("t_unit_basic_info", "total_building_area"),
    ("t_water_source", "capacity"),
}

DATE_FIELDS = {("t_plan_document", "revision_time")}
PHONE_FIELDS = {("t_unit_basic_info", "contact_phone")}
YES_NO_FIELDS = {
    ("t_fire_facility_summary", "auto_alarm_system"),
    ("t_fire_facility_summary", "auto_sprinkler_system"),
    ("t_fire_facility_summary", "emergency_broadcast_system"),
    ("t_fire_facility_summary", "smoke_control_system"),
}
