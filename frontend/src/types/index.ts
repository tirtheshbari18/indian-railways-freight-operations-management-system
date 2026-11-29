export type UserRole =
  | "ADMIN"
  | "OPERATIONS_CONTROLLER"
  | "YARD_MASTER"
  | "COMMERCIAL_CLERK"
  | "AUDITOR"
  | "CUSTOMER_VIEWER";

export interface User {
  id: number;
  username: string;
  email: string;
  full_name: string;
  role: UserRole;
  party_id: number | null;
  assigned_terminal_id: number | null;
  is_active: boolean;
  created_at: string;
}

export interface DemoAccountHint {
  username: string;
  role: UserRole;
  full_name: string;
  description: string;
  demo_password: string;
}

export interface Terminal {
  id: number;
  code: string;
  name: string;
  terminal_type: string;
  zone_code: string;
  division_code: string;
  state: string;
  capacity_rakes: number;
  loading_bays: number;
  latitude: number;
  longitude: number;
  is_synthetic: boolean;
  created_at: string;
  active_rakes_count?: number;
  available_wagons_count?: number;
  sick_wagons_count?: number;
  active_consignments_count?: number;
  utilization_pct?: number;
}

export interface Party {
  id: number;
  party_code: string;
  name: string;
  party_type: string;
  gstin: string;
  contact_person: string;
  contact_email: string;
  contact_phone: string;
  city: string;
  credit_tier: string;
  is_active: boolean;
  is_masked: boolean;
}

export interface Commodity {
  id: number;
  code: string;
  name: string;
  category: string;
  tariff_class: string;
  standard_rate_per_tonne_km: number;
  loading_norm_tonnes_per_wagon: number;
  hazardous: boolean;
}

export interface Wagon {
  id: number;
  wagon_number: string;
  wagon_type: "BOXN" | "BCN" | "BCNA" | "BTPN" | "BLC" | "BRN";
  tare_tonnes: number;
  carrying_capacity_tonnes: number;
  status: "AVAILABLE" | "ALLOCATED" | "LOADING" | "IN_TRANSIT" | "UNLOADING" | "SICK_LINE";
  current_terminal_id: number | null;
  assigned_rake_id: number | null;
  fitness_valid_until: string | null;
  remarks: string | null;
  current_terminal: Terminal | null;
}

export interface Rake {
  id: number;
  rake_number: string;
  traction_type: string;
  loco_number: string | null;
  status: "FORMING" | "LOADED" | "DISPATCHED" | "IN_TRANSIT" | "ARRIVED" | "UNLOADED" | "RELEASED";
  origin_terminal_id: number;
  destination_terminal_id: number;
  current_terminal_id: number | null;
  target_wagon_count: number;
  scheduled_departure: string | null;
  actual_departure: string | null;
  eta: string | null;
  actual_arrival: string | null;
  origin_terminal: Terminal | null;
  destination_terminal: Terminal | null;
  current_terminal: Terminal | null;
  assigned_wagon_count: number;
}

export interface OperationalEvent {
  id: number;
  consignment_id: number | null;
  rake_id: number | null;
  terminal_id: number | null;
  event_type: string;
  delay_reason_code: string | null;
  delay_minutes: number;
  location_note: string | null;
  remarks: string | null;
  recorded_by_id: number | null;
  occurred_at: string;
  terminal: Terminal | null;
}

export interface DocumentMetadata {
  id: number;
  consignment_id: number;
  doc_type: string;
  title: string;
  file_name: string;
  mime_type: string;
  file_size_bytes: number;
  sha256_checksum: string;
  visibility: string;
  uploaded_by_id: number | null;
  uploaded_at: string;
}

export interface Consignment {
  id: number;
  rr_number: string;
  consignor_id: number;
  consignee_id: number;
  origin_terminal_id: number;
  destination_terminal_id: number;
  commodity_id: number;
  rake_id: number | null;
  wagon_count_requested: number;
  weight_tonnes: number;
  distance_km: number;
  freight_amount_inr: number | null;
  commercial_fields_masked: boolean;
  priority: "STANDARD" | "PRIORITY" | "ESSENTIAL";
  status: string;
  delay_reason_code: string | null;
  total_delay_minutes: number;
  booked_at: string;
  expected_delivery_at: string | null;
  delivered_at: string | null;
  remarks: string | null;
  is_demo_data: boolean;
  updated_at: string;
  consignor: Party | null;
  consignee: Party | null;
  origin_terminal: Terminal | null;
  destination_terminal: Terminal | null;
  commodity: Commodity | null;
  rake_number: string | null;
}

export interface ConsignmentDetail extends Consignment {
  allowed_next_statuses: string[];
  events: OperationalEvent[];
  documents: DocumentMetadata[];
}

export interface DashboardSummary {
  total_consignments: number;
  active_consignments: number;
  delivered_consignments: number;
  detained_consignments: number;
  total_tonnage_active: number;
  rakes_in_transit: number;
  rakes_forming_or_loading: number;
  wagons_available: number;
  wagons_sick_line: number;
  on_time_rate_pct: number;
  demo_disclaimer: string;
  integration_mode: string;
}

export interface AnalyticsOverview {
  delay_breakdown: {
    delay_reason_code: string;
    label: string;
    event_count: number;
    total_delay_minutes: number;
  }[];
  commodity_breakdown: {
    commodity_code: string;
    commodity_name: string;
    category: string;
    consignment_count: number;
    total_tonnes: number;
    total_freight_inr: number | null;
  }[];
  top_routes: {
    origin_code: string;
    destination_code: string;
    origin_name: string;
    destination_name: string;
    consignment_count: number;
    total_tonnes: number;
    avg_delay_minutes: number;
  }[];
  status_distribution: Record<string, number>;
  commercial_values_masked: boolean;
}

export interface AuditLog {
  id: number;
  actor_id: number | null;
  actor_username: string;
  actor_role: string;
  action: string;
  entity_type: string;
  entity_id: string;
  summary: string;
  details_json: string | null;
  ip_address: string | null;
  created_at: string;
}

export interface ImportResult {
  imported_count: number;
  skipped_count: number;
  errors: { row_number: number; identifier: string; error: string }[];
  created_ids: string[];
}


export interface LocomotiveClass {
  id: number;
  class_code: string;
  family_name: string;
  nickname: string | null;
  service_category: string;
  traction_type: "ELECTRIC" | "DIESEL";
  manufacturer: string;
  horsepower: number;
  max_speed_kmph: number;
  starting_tractive_effort_kn: number;
  continuous_tractive_effort_kn: number;
  axle_load_tonnes: number;
  total_weight_tonnes: number;
  traction_motors: number;
  wheel_arrangement: string;
  gauge: string;
  brake_system: string;
  default_livery: string;
  dfc_compatible: boolean;
  permitted_corridors: string;
  signalling_compatibility: string;
  operating_restrictions: string | null;
  is_retired_class: boolean;
  data_provenance: string;
}

export interface LocomotiveMaintenanceLog {
  id: number;
  locomotive_id: number;
  schedule_type: string;
  shed_code: string;
  summary: string;
  cleared_for_service: boolean;
  performed_at: string;
}

export interface Locomotive {
  id: number;
  loco_number: string;
  class_id: number;
  railway_zone: string;
  loco_shed: string;
  status: "OPERATIONAL" | "UNDER_MAINTENANCE" | "RETIRED" | "PRESERVED" | "ALLOCATED";
  current_terminal_id: number | null;
  dfc_authorized: boolean;
  livery: string;
  last_poh_date: string | null;
  next_schedule_date: string | null;
  remarks: string | null;
  loco_class: LocomotiveClass;
  current_terminal: Terminal | null;
  maintenance_logs: LocomotiveMaintenanceLog[];
}

export interface WagonTypeSpec {
  id: number;
  type_code: string;
  full_name: string;
  category: "OPEN" | "COVERED" | "HOPPER" | "FLAT" | "TANK" | "SPECIAL";
  tare_tonnes: number;
  permissible_payload_tonnes: number;
  gross_weight_tonnes: number;
  axle_load_tonnes: number;
  length_mm: number;
  width_mm: number;
  height_mm: number;
  num_axles: number;
  bogie_type: string;
  coupler_type: string;
  brake_system: string;
  loading_unloading_mechanism: string;
  compatible_commodities: string;
  ownership_type: string;
  route_compatibility: string;
  dfc_compatible: boolean;
  max_speed_kmph: number;
  hazmat_class: string | null;
  spec_provenance: string;
}

export interface DfcCorridor {
  id: number;
  code: string;
  name: string;
  total_length_km: number;
  status: string;
  traction_system: string;
  max_axle_load_tonnes: number;
  signalling_system: string;
  funding_partner: string | null;
  is_operational: boolean;
  description: string | null;
}

export interface DfcStation {
  id: number;
  corridor_id: number;
  station_code: string;
  station_name: string;
  chainage_km: number;
  station_type: string;
  section_status: "OPERATIONAL" | "UNDER_CONSTRUCTION" | "PROPOSED";
  loop_lines_count: number;
  max_train_length_m: number;
  has_ohe_substation: boolean;
  has_maintenance_depot: boolean;
  ir_interchange_code: string | null;
  state: string;
  latitude: number;
  longitude: number;
  yard_layout_notes: string | null;
}

export interface TrackSection {
  id: number;
  corridor_id: number;
  from_station_id: number;
  to_station_id: number;
  section_name: string;
  distance_km: number;
  section_status: string;
  max_speed_kmph: number;
  max_axle_load_tonnes: number;
  max_train_length_m: number;
  track_config: string;
  signalling: string;
  current_occupancy_trains: number;
  congestion_level: "LOW" | "MODERATE" | "HIGH";
  speed_restriction_kmph: number | null;
  from_station: DfcStation | null;
  to_station: DfcStation | null;
}

export interface RakePreset {
  code: string;
  name: string;
  wagon_type_code: string;
  wagon_count: number;
  default_cargo_per_wagon_tonnes: number;
  recommended_commodity_code: string;
  recommended_loco_class: string;
  description: string;
}

export interface FormationValidationResult {
  is_valid: boolean;
  errors: string[];
  warnings: string[];
  wagon_count: number;
  total_length_m: number;
  total_tare_tonnes: number;
  total_cargo_tonnes: number;
  gross_weight_tonnes: number;
  max_wagon_axle_load_tonnes: number;
  loco_axle_load_tonnes: number;
  required_hp: number;
  available_hp: number;
  brake_continuity_pct: number;
  max_permissible_speed_kmph: number;
  estimated_distance_km: number;
}

export interface TrainMovement {
  id: number;
  station_id: number | null;
  movement_type: string;
  speed_kmph: number;
  delay_minutes: number;
  notes: string | null;
  occurred_at: string;
  station: DfcStation | null;
}

export interface FreightTrain {
  id: number;
  train_number: string;
  train_name: string;
  freight_category: string;
  commodity_id: number;
  corridor_id: number;
  origin_station_id: number;
  destination_station_id: number;
  current_station_id: number | null;
  next_station_id: number | null;
  lead_locomotive_id: number | null;
  banking_locomotive_id: number | null;
  multi_unit_mode: string;
  rake_preset_code: string | null;
  wagon_type_code: string;
  wagon_count: number;
  total_length_m: number;
  total_tare_tonnes: number;
  total_cargo_tonnes: number;
  gross_weight_tonnes: number;
  calculated_axle_load_tonnes: number;
  required_hp: number;
  available_hp: number;
  brake_continuity_pct: number;
  status: string;
  current_speed_kmph: number;
  direction: string;
  distance_travelled_km: number;
  total_distance_km: number;
  scheduled_departure: string | null;
  actual_departure: string | null;
  eta: string | null;
  delay_minutes: number;
  loading_terminal_code: string | null;
  unloading_terminal_code: string | null;
  scheduled_route_note: string | null;
  actual_route_note: string | null;
  interchange_handover_note: string | null;
  validation_warnings_json: string | null;
  is_simulation: boolean;
  commodity: Commodity | null;
  corridor: DfcCorridor | null;
  origin_station: DfcStation | null;
  destination_station: DfcStation | null;
  current_station: DfcStation | null;
  next_station: DfcStation | null;
  lead_locomotive: Locomotive | null;
  banking_locomotive: Locomotive | null;
  movements: TrainMovement[];
}
