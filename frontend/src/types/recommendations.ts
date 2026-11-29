export interface EvidenceItem {
  signal_id: string;
  value_as_cited?: number | string | null;
}

export interface RecommendationItem {
  id: string;
  title: string;
  category: string;
  priority: 'high' | 'medium' | 'low';
  confidence: number;
  confidence_reason: string;
  rationale: string;
  evidence: EvidenceItem[];
  action_steps: string[];
  expected_impact: string;
  success_metric: string;
  source: 'rule' | 'baseline' | 'llm' | 'llm_repaired' | 'rule_fallback';
}

export interface AIStatusBlock {
  status: 'ok' | 'partial_fallback' | 'fallback' | 'not_configured';
  provider: string;
  model_used?: string | null;
  prompt_version: string;
  latency_ms: number;
  attempts: number;
  tokens_in?: number | null;
  tokens_out?: number | null;
  fallback_reason?: string | null;
  validation: Record<string, any>;
}

export interface RecommendationsResponse {
  meta: {
    dataset_id: string;
    generated_at: string;
    duration_ms: number;
    cached: boolean;
    recommendation_count: number;
    engine: string;
  };
  ai: AIStatusBlock;
  executive_summary?: string | null;
  recommendations: RecommendationItem[];
}
