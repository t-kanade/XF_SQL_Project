# SQLBase Natural Language Mapping

Use this reference for `/Users/lynk/Documents/SQLBase/data/sqlbase.db` and related files in the SQLBase workspace.

## Dialect And Core Relationship

- Dialect: SQLite.
- Primary key for a plan/unit: `t_plan_basic.plan_id`.
- Most detail tables join to plans by `plan_id`.
- Prefer `t_plan_basic b` as the anchor for unit-name filters.
- `t_field_metadata` stores authoritative Chinese field nicknames.

Common join pattern:

```sql
FROM t_detail_table d
JOIN t_plan_basic b ON b.plan_id = d.plan_id
LEFT JOIN t_unit_basic_info u ON u.plan_id = d.plan_id
```

## Business Term To Table Map

| User phrase | Primary table | Notes |
|---|---|---|
| 预案, 预案编号, 单位名称, 站级 | `t_plan_basic` | Root table. |
| 单位信息, 地址, 联系人, 建筑, 面积, 性质, 周边, 行驶路线 | `t_unit_basic_info` | One row per plan. |
| 消防设施, 报警系统, 喷淋, 广播, 防排烟, 消火栓, 楼梯, 安全出口 | `t_fire_facility_summary` | One row per plan. |
| 水源, 消防水池, 室外水源, 补给方式, 水源位置 | `t_water_source` | Multiple rows per plan. |
| 消防泵, 水泵接合器, 扬程, 流量 | `t_fire_pump` | Multiple rows per plan. |
| 重点部位, 危险性, 使用性质 | `t_key_part` | Multiple rows per plan. |
| 重点提示 | `t_key_prompt` | One row per plan. |
| 图片, 平面图, 照片, 图片路径 | `t_image_asset` | Multiple rows per plan. |
| 风险, 风险评估 | `t_risk_assessment` | Multiple rows per plan. |
| 措施, 处置措施, 处置对策, 灭火措施, 常见灭火措施 | `t_disposal_measure` | Multiple rows per plan. |
| 灾情, 灾情假设, 场景 | `t_disaster_scenario` | Multiple rows per plan. |
| 通信, 联络 | `t_communication` | Multiple rows per plan. |
| 力量, 调派, 作战单位, 车辆, 任务分工 | `t_force_deployment` | Multiple rows per plan. |

## Field Nickname Map

### `t_plan_basic`

| Field | Chinese |
|---|---|
| `plan_id` | 预案ID |
| `plan_no` | 预案编号 |
| `station_level` | 站级 |
| `unit_name` | 单位名称 |

### `t_plan_document`

| Field | Chinese |
|---|---|
| `plan_id` | 预案ID |
| `compilation_unit` | 编制单位 |
| `revision_time` | 修订时间 |
| `drafter` | 制定人 |
| `reviewer` | 审核人 |

### `t_unit_basic_info`

| Field | Chinese |
|---|---|
| `plan_id` | 预案ID |
| `unit_name` | 单位名称 |
| `unit_address` | 单位地址 |
| `unit_contact` | 单位联系人 |
| `contact_phone` | 联系人电话 |
| `staff_total` | 人员总数 |
| `building_height` | 建筑高度 |
| `building_floors` | 建筑层数 |
| `building_structure` | 建筑结构 |
| `land_area` | 占地面积 |
| `total_building_area` | 总建筑面积 |
| `main_property` | 主要性质 |
| `neighbor_east` | 毗邻建筑-东 |
| `neighbor_south` | 毗邻建筑-南 |
| `neighbor_west` | 毗邻建筑-西 |
| `neighbor_north` | 毗邻建筑-北 |
| `jurisdiction_route_time` | 辖区中队行驶路线及时间 |

### `t_fire_facility_summary`

| Field | Chinese |
|---|---|
| `plan_id` | 预案ID |
| `fire_control_room_location` | 消防控制室位置 |
| `auto_alarm_system` | 自动报警系统 |
| `auto_sprinkler_system` | 自动喷水系统 |
| `emergency_broadcast_system` | 应急广播系统 |
| `smoke_control_system` | 防排烟系统 |
| `outdoor_hydrant_count` | 室外消火栓数量 |
| `outdoor_hydrant_locations` | 室外消火栓位置分布 |
| `fire_elevator_info` | 消防电梯数量及位置 |
| `evacuation_stair_info` | 疏散楼梯数量及位置 |
| `safety_exit_info` | 安全出口数量及位置 |
| `indoor_hydrant_count` | 室内消火栓数量 |
| `standard_floor_indoor_hydrant_info` | 标准层室内消火栓数量及位置 |

### `t_water_source`

| Field | Chinese |
|---|---|
| `id` | 自增ID |
| `plan_id` | 预案ID |
| `source_type` | 水源类型 |
| `quantity` | 数量 |
| `location` | 位置 |
| `capacity` | 总容量 |
| `supply_method` | 补给方式 |
| `remark` | 备注 |

### `t_fire_pump`

| Field | Chinese |
|---|---|
| `id` | 自增ID |
| `plan_id` | 预案ID |
| `pump_type` | 消防泵类型 |
| `quantity` | 数量 |
| `lift` | 扬程 |
| `flow` | 流量 |
| `adapter_quantity` | 水泵接合器数量 |
| `adapter_location` | 水泵接合器位置 |
| `remark` | 备注 |

### `t_key_part`

| Field | Chinese |
|---|---|
| `id` | 自增ID |
| `plan_id` | 预案ID |
| `part_no` | 重点部位序号 |
| `part_name` | 重点部位名称 |
| `location` | 重点部位所在位置 |
| `building_structure` | 建筑结构 |
| `use_property` | 使用性质 |
| `floor_height` | 建筑层高 |
| `main_risk` | 主要危险性 |

### Other Detail Tables

| Table | Field | Chinese |
|---|---|---|
| `t_key_prompt` | `prompt_content` | 重点提示内容 |
| `t_image_asset` | `image_no` | 图片序号 |
| `t_image_asset` | `image_name` | 图片名称 |
| `t_image_asset` | `source_path` | 图片路径 |
| `t_risk_assessment` | `risk_no` | 风险序号 |
| `t_risk_assessment` | `risk_content` | 风险内容 |
| `t_disposal_measure` | `measure_type` | 措施类型 |
| `t_disposal_measure` | `measure_no` | 措施序号 |
| `t_disposal_measure` | `measure_content` | 措施内容 |
| `t_disaster_scenario` | `scenario_no` | 灾情假设序号 |
| `t_disaster_scenario` | `scenario_name` | 灾情假设名称 |
| `t_disaster_scenario` | `scenario_content` | 灾情假设内容 |
| `t_communication` | `communication_no` | 通信序号 |
| `t_communication` | `communication_content` | 通信内容 |
| `t_force_deployment` | `stage` | 力量阶段 |
| `t_force_deployment` | `force_unit` | 作战单位 |
| `t_force_deployment` | `vehicle` | 调集车辆 |
| `t_force_deployment` | `task` | 任务分工 |

## Synonym And Ambiguity Rules

- "医院" should first match exact unit/property text: `unit_name LIKE '%医院%'` or `main_property LIKE '%医院%'`.
- If exact hospital matching returns no rows, offer a broader medical-care match such as `%护理院%`, `%敬老院%`, `%养老院%`, but state that it is an expansion.
- "常见" usually means aggregation. Use `COUNT(*)`, `GROUP BY`, and `ORDER BY COUNT(*) DESC` when multiple rows can share a content/category.
- If "常见灭火措施" asks for actual measure text, use `t_disposal_measure.measure_content`; if it asks for measure categories, use `measure_type`.
- "某单位的 X 信息" usually means filter by `b.unit_name LIKE '%某单位%'` and select fields from the X table.
- "水源信息" means `source_type`, `quantity`, `location`, `capacity`, `supply_method`, `remark`.

## Example Patterns

Water-source lookup:

```sql
SELECT
  b.unit_name AS "单位名称",
  w.source_type AS "水源类型",
  w.quantity AS "数量",
  w.location AS "位置",
  w.capacity AS "总容量",
  w.supply_method AS "补给方式",
  w.remark AS "备注"
FROM t_water_source w
JOIN t_plan_basic b ON b.plan_id = w.plan_id
WHERE b.unit_name LIKE '%常州工学院新北校区%'
ORDER BY w.id;
```

Disposal-measure lookup by broad care facility match:

```sql
SELECT
  b.unit_name AS "单位名称",
  u.main_property AS "主要性质",
  d.measure_type AS "措施类型",
  d.measure_no AS "措施序号",
  d.measure_content AS "灭火措施"
FROM t_disposal_measure d
JOIN t_plan_basic b ON b.plan_id = d.plan_id
LEFT JOIN t_unit_basic_info u ON u.plan_id = d.plan_id
WHERE
  b.unit_name LIKE '%医院%'
  OR u.main_property LIKE '%医院%'
  OR b.unit_name LIKE '%护理院%'
  OR u.main_property LIKE '%护理院%'
  OR b.unit_name LIKE '%敬老院%'
  OR u.main_property LIKE '%敬老院%'
ORDER BY b.unit_name, d.measure_no;
```
