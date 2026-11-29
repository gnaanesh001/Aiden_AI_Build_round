export interface DatasetSummary {
  id: string;
  name: string;
  original_filename: string;
  content_sha256: string;
  uploaded_at: string;
  row_count: number;
  rejected_row_count: number;
  date_min?: string | null;
  date_max?: string | null;
  status: 'ready' | 'partial' | 'failed';
}

export interface IngestionErrorItem {
  line_number: number;
  column: string;
  reason: string;
  raw_value?: string | null;
}

export interface DatasetUploadResponse {
  dataset: DatasetSummary;
  deduplicated: boolean;
  rows_ingested: number;
  rows_rejected: number;
  error_sample: IngestionErrorItem[];
}

export interface MetricStats {
  mean: number;
  median: number;
  mode: number[];
  std?: number | null;
  min: number;
  max: number;
  count: number;
}

export interface StatisticsBlock {
  attendance_rate?: MetricStats | null;
  interactions_per_member?: MetricStats | null;
  interaction_count?: MetricStats | null;
  events_attended_per_member?: MetricStats | null;
  duration_minutes?: MetricStats | null;
}

export interface BreakdownItem {
  key: string;
  records: number;
  attendance_rate?: number | null;
  total_interactions: number;
  mean_interactions?: number | null;
  weekday_num?: number | null;
}

export interface WeeklyDataPoint {
  week_start: string;
  active_members: number;
  attendance_rate?: number | null;
  total_interactions: number;
  event_count: number;
}

export interface TrendInfo {
  slope: number;
  normalized_slope?: number | null;
  r_squared: number;
  direction: 'growing' | 'declining' | 'stable' | 'insufficient_data';
  sufficient_data: boolean;
  week_count: number;
}

export interface SegmentBlock {
  counts: Record<string, number>;
  percentages: Record<string, number>;
  concentration: {
    gini: number;
    top_10_pct_share: number;
  };
  total_members: number;
}

export interface AnomalyItem {
  kind: string;
  target: string;
  value: number;
  expected: number;
  z_score: number;
  direction: 'high' | 'low';
}

export interface AnalysisResponse {
  meta: {
    dataset_id: string;
    rows: number;
    date_range: { min?: string | null; max?: string | null };
    analysis_version: string;
    generated_at: string;
    duration_ms: number;
    cached: boolean;
  };
  statistics: StatisticsBlock;
  breakdowns: {
    by_event_type?: BreakdownItem[];
    by_weekday?: BreakdownItem[];
    by_interaction_type?: BreakdownItem[];
    by_channel?: BreakdownItem[];
  };
  time_series: {
    weekly: WeeklyDataPoint[];
    trend: TrendInfo;
  };
  segments: SegmentBlock;
  anomalies: AnomalyItem[];
}
import './recommendations';
export * from './recommendations';
