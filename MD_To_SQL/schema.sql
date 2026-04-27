PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS t_plan_basic (
  plan_id TEXT PRIMARY KEY,
  plan_no TEXT NOT NULL,
  station_level TEXT,
  unit_name TEXT
);

CREATE TABLE IF NOT EXISTS t_plan_document (
  plan_id TEXT PRIMARY KEY,
  compilation_unit TEXT,
  revision_time TEXT,
  drafter TEXT,
  reviewer TEXT,
  FOREIGN KEY (plan_id) REFERENCES t_plan_basic(plan_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS t_unit_basic_info (
  plan_id TEXT PRIMARY KEY,
  unit_name TEXT,
  unit_address TEXT,
  unit_contact TEXT,
  contact_phone TEXT,
  staff_total INTEGER,
  building_height TEXT,
  building_floors TEXT,
  building_structure TEXT,
  land_area REAL,
  total_building_area REAL,
  main_property TEXT,
  neighbor_east TEXT,
  neighbor_south TEXT,
  neighbor_west TEXT,
  neighbor_north TEXT,
  jurisdiction_route_time TEXT,
  FOREIGN KEY (plan_id) REFERENCES t_plan_basic(plan_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS t_fire_facility_summary (
  plan_id TEXT PRIMARY KEY,
  fire_control_room_location TEXT,
  auto_alarm_system TEXT,
  auto_sprinkler_system TEXT,
  emergency_broadcast_system TEXT,
  smoke_control_system TEXT,
  outdoor_hydrant_count INTEGER,
  outdoor_hydrant_locations TEXT,
  fire_elevator_info TEXT,
  evacuation_stair_info TEXT,
  safety_exit_info TEXT,
  indoor_hydrant_count INTEGER,
  standard_floor_indoor_hydrant_info TEXT,
  FOREIGN KEY (plan_id) REFERENCES t_plan_basic(plan_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS t_water_source (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  plan_id TEXT NOT NULL,
  source_type TEXT,
  quantity INTEGER,
  location TEXT,
  capacity REAL,
  supply_method TEXT,
  remark TEXT,
  FOREIGN KEY (plan_id) REFERENCES t_plan_basic(plan_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS t_fire_pump (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  plan_id TEXT NOT NULL,
  pump_type TEXT,
  quantity INTEGER,
  lift TEXT,
  flow TEXT,
  adapter_quantity INTEGER,
  adapter_location TEXT,
  remark TEXT,
  FOREIGN KEY (plan_id) REFERENCES t_plan_basic(plan_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS t_key_part (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  plan_id TEXT NOT NULL,
  part_no INTEGER,
  part_name TEXT,
  location TEXT,
  building_structure TEXT,
  use_property TEXT,
  floor_height TEXT,
  main_risk TEXT,
  FOREIGN KEY (plan_id) REFERENCES t_plan_basic(plan_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS t_key_prompt (
  plan_id TEXT PRIMARY KEY,
  prompt_content TEXT,
  FOREIGN KEY (plan_id) REFERENCES t_plan_basic(plan_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS t_image_asset (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  plan_id TEXT NOT NULL,
  image_no INTEGER,
  image_name TEXT,
  source_path TEXT,
  remark TEXT,
  FOREIGN KEY (plan_id) REFERENCES t_plan_basic(plan_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS t_risk_assessment (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  plan_id TEXT NOT NULL,
  risk_no INTEGER,
  risk_content TEXT,
  FOREIGN KEY (plan_id) REFERENCES t_plan_basic(plan_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS t_disposal_measure (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  plan_id TEXT NOT NULL,
  measure_type TEXT,
  measure_no INTEGER,
  measure_content TEXT,
  remark TEXT,
  FOREIGN KEY (plan_id) REFERENCES t_plan_basic(plan_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS t_disaster_scenario (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  plan_id TEXT NOT NULL,
  scenario_no INTEGER,
  scenario_name TEXT,
  scenario_content TEXT,
  FOREIGN KEY (plan_id) REFERENCES t_plan_basic(plan_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS t_communication (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  plan_id TEXT NOT NULL,
  communication_no INTEGER,
  communication_content TEXT,
  FOREIGN KEY (plan_id) REFERENCES t_plan_basic(plan_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS t_force_deployment (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  plan_id TEXT NOT NULL,
  stage TEXT,
  force_unit TEXT,
  vehicle TEXT,
  task TEXT,
  FOREIGN KEY (plan_id) REFERENCES t_plan_basic(plan_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS t_field_metadata (
  table_name TEXT NOT NULL,
  field_name TEXT NOT NULL,
  field_nickname TEXT NOT NULL,
  PRIMARY KEY (table_name, field_name)
);

INSERT OR REPLACE INTO t_field_metadata (table_name, field_name, field_nickname) VALUES
('t_plan_basic', 'plan_id', '预案ID'),
('t_plan_basic', 'plan_no', '预案编号'),
('t_plan_basic', 'station_level', '站级'),
('t_plan_basic', 'unit_name', '单位名称'),
('t_plan_document', 'plan_id', '预案ID'),
('t_plan_document', 'compilation_unit', '编制单位'),
('t_plan_document', 'revision_time', '修订时间'),
('t_plan_document', 'drafter', '制定人'),
('t_plan_document', 'reviewer', '审核人'),
('t_unit_basic_info', 'plan_id', '预案ID'),
('t_unit_basic_info', 'unit_name', '单位名称'),
('t_unit_basic_info', 'unit_address', '单位地址'),
('t_unit_basic_info', 'unit_contact', '单位联系人'),
('t_unit_basic_info', 'contact_phone', '联系人电话'),
('t_unit_basic_info', 'staff_total', '人员总数'),
('t_unit_basic_info', 'building_height', '建筑高度'),
('t_unit_basic_info', 'building_floors', '建筑层数'),
('t_unit_basic_info', 'building_structure', '建筑结构'),
('t_unit_basic_info', 'land_area', '占地面积'),
('t_unit_basic_info', 'total_building_area', '总建筑面积'),
('t_unit_basic_info', 'main_property', '主要性质'),
('t_unit_basic_info', 'neighbor_east', '毗邻建筑-东'),
('t_unit_basic_info', 'neighbor_south', '毗邻建筑-南'),
('t_unit_basic_info', 'neighbor_west', '毗邻建筑-西'),
('t_unit_basic_info', 'neighbor_north', '毗邻建筑-北'),
('t_unit_basic_info', 'jurisdiction_route_time', '辖区中队行驶路线及时间'),
('t_fire_facility_summary', 'plan_id', '预案ID'),
('t_fire_facility_summary', 'fire_control_room_location', '消防控制室位置'),
('t_fire_facility_summary', 'auto_alarm_system', '自动报警系统'),
('t_fire_facility_summary', 'auto_sprinkler_system', '自动喷水系统'),
('t_fire_facility_summary', 'emergency_broadcast_system', '应急广播系统'),
('t_fire_facility_summary', 'smoke_control_system', '防排烟系统'),
('t_fire_facility_summary', 'outdoor_hydrant_count', '室外消火栓数量'),
('t_fire_facility_summary', 'outdoor_hydrant_locations', '室外消火栓位置分布'),
('t_fire_facility_summary', 'fire_elevator_info', '消防电梯数量及位置'),
('t_fire_facility_summary', 'evacuation_stair_info', '疏散楼梯数量及位置'),
('t_fire_facility_summary', 'safety_exit_info', '安全出口数量及位置'),
('t_fire_facility_summary', 'indoor_hydrant_count', '室内消火栓数量'),
('t_fire_facility_summary', 'standard_floor_indoor_hydrant_info', '标准层室内消火栓数量及位置'),
('t_water_source', 'id', '自增ID'),
('t_water_source', 'plan_id', '预案ID'),
('t_water_source', 'source_type', '水源类型'),
('t_water_source', 'quantity', '数量'),
('t_water_source', 'location', '位置'),
('t_water_source', 'capacity', '总容量'),
('t_water_source', 'supply_method', '补给方式'),
('t_water_source', 'remark', '备注'),
('t_fire_pump', 'id', '自增ID'),
('t_fire_pump', 'plan_id', '预案ID'),
('t_fire_pump', 'pump_type', '消防泵类型'),
('t_fire_pump', 'quantity', '数量'),
('t_fire_pump', 'lift', '扬程'),
('t_fire_pump', 'flow', '流量'),
('t_fire_pump', 'adapter_quantity', '水泵接合器数量'),
('t_fire_pump', 'adapter_location', '水泵接合器位置'),
('t_fire_pump', 'remark', '备注'),
('t_key_part', 'id', '自增ID'),
('t_key_part', 'plan_id', '预案ID'),
('t_key_part', 'part_no', '重点部位序号'),
('t_key_part', 'part_name', '重点部位名称'),
('t_key_part', 'location', '重点部位所在位置'),
('t_key_part', 'building_structure', '建筑结构'),
('t_key_part', 'use_property', '使用性质'),
('t_key_part', 'floor_height', '建筑层高'),
('t_key_part', 'main_risk', '主要危险性'),
('t_key_prompt', 'plan_id', '预案ID'),
('t_key_prompt', 'prompt_content', '重点提示内容'),
('t_image_asset', 'id', '自增ID'),
('t_image_asset', 'plan_id', '预案ID'),
('t_image_asset', 'image_no', '图片序号'),
('t_image_asset', 'image_name', '图片名称'),
('t_image_asset', 'source_path', '图片路径'),
('t_image_asset', 'remark', '备注'),
('t_risk_assessment', 'id', '自增ID'),
('t_risk_assessment', 'plan_id', '预案ID'),
('t_risk_assessment', 'risk_no', '风险序号'),
('t_risk_assessment', 'risk_content', '风险内容'),
('t_disposal_measure', 'id', '自增ID'),
('t_disposal_measure', 'plan_id', '预案ID'),
('t_disposal_measure', 'measure_type', '措施类型'),
('t_disposal_measure', 'measure_no', '措施序号'),
('t_disposal_measure', 'measure_content', '措施内容'),
('t_disposal_measure', 'remark', '备注'),
('t_disaster_scenario', 'id', '自增ID'),
('t_disaster_scenario', 'plan_id', '预案ID'),
('t_disaster_scenario', 'scenario_no', '灾情假设序号'),
('t_disaster_scenario', 'scenario_name', '灾情假设名称'),
('t_disaster_scenario', 'scenario_content', '灾情假设内容'),
('t_communication', 'id', '自增ID'),
('t_communication', 'plan_id', '预案ID'),
('t_communication', 'communication_no', '通信序号'),
('t_communication', 'communication_content', '通信内容'),
('t_force_deployment', 'id', '自增ID'),
('t_force_deployment', 'plan_id', '预案ID'),
('t_force_deployment', 'stage', '力量阶段'),
('t_force_deployment', 'force_unit', '作战单位'),
('t_force_deployment', 'vehicle', '调集车辆'),
('t_force_deployment', 'task', '任务分工');
