export type SourceLabel = "user-provided" | "measured" | "reference dataset" | "assumed";

export interface Project {
  id: string;
  project_name: string;
  building_type: string;
  location: string;
  created_at: string | null;
  assessment_count?: number;
}

export interface ValidationIssue {
  field: string;
  message: string;
  allowed_range: string | null;
  severity: string;
}

export interface Validation {
  valid: boolean;
  issues: ValidationIssue[];
  error_messages: string[];
  omissions?: string[];
}

export interface BreakdownItem {
  key: string;
  label: string;
  sensible_w: number;
  latent_w: number;
  total_w: number;
  method_id: string;
}

export interface Calculation {
  sensible_load_w: number;
  latent_load_w: number;
  total_load_w: number;
  conversions: {
    total_kw: number;
    total_btu_h: number;
    total_tr: number;
    sensible_kw: number;
    latent_kw: number;
  };
  component_breakdown: BreakdownItem[];
  geometry: {
    floor_area_m2: number;
    volume_m3: number;
    gross_wall_area_m2: number;
    net_wall_area_m2: number;
  };
  design_conditions: Record<string, number | null>;
  assumptions: string[];
  omissions: string[];
  method_id: string;
  method_ids: Record<string, string>;
  method_limits: string[];
}

export interface Capacity {
  recommended: boolean;
  reason?: string;
  capacity_range_kw?: { min: number; max: number };
  capacity_range_tr?: { min: number; max: number };
  selected_capacity_tr?: number;
  selected_capacity_kw?: number;
  difference_kw?: number;
  difference_pct?: number;
  flags?: string[];
  explanation?: string;
  assumptions?: string[];
  sizing_margin_pct?: number;
  oversizing_threshold_pct?: number;
}

export interface Recommendation {
  id: string;
  recommendation_type: string;
  contributor_key: string;
  contributor_label: string;
  contribution_w: number;
  contribution_pct: number;
  description: string;
  priority: number;
}

export interface Explanation {
  role: string;
  agent: string;
  text: string;
  source: "ai-grounded" | "deterministic" | "deterministic-tool";
  status: string;
  message?: string;
}

export interface AssessmentRecord {
  id: string;
  created_at: string | null;
  project_id: string;
  project: Project;
  room: {
    id: string;
    room_name: string;
    floor_level: string | null;
    length_m: number;
    width_m: number;
    height_m: number;
    orientation: string;
    occupancy: number;
    envelope: Record<string, string | number> | null;
  };
  input_snapshot: Record<string, unknown>;
  calculation: Calculation;
  capacity: Capacity;
  recommendations: Recommendation[];
  explanations: Record<string, Explanation>;
  validation?: Validation;
}

export interface ReferenceOptions {
  building_types: { value: string; label: string }[];
  orientations: { value: string; label: string }[];
  wall_types: { value: string; label: string; source: string }[];
  roof_types: { value: string; label: string; source: string }[];
  glazing_types: { value: string; label: string; source: string }[];
  shading_types: { value: string; label: string; source: string }[];
  karachi_design_conditions: {
    outdoor_db_c: number;
    outdoor_wb_c: number;
    indoor_db_c: number;
    source: string;
  };
  source_labels: string[];
  nominal_capacity_tr_steps: number[];
  sizing_margin_pct: number;
  oversizing_margin_pct: number;
  units: string;
  method: { id: string; limits: string[] };
}

export interface AskAnswer extends Explanation {}
