// Mirrors backend/app/schemas/ai.py, ml.py, system.py and auth.py.

export interface Citation {
  source_path: string
  title: string
  chunk_index: number
  score: number
  excerpt: string
  // Heading path of the section the excerpt came from ("" if none).
  section?: string
}

export interface KnowledgeQueryResponse {
  status: 'answered' | 'no_context' | 'empty_knowledge_base'
  question: string
  answer: string | null
  citations: Citation[]
  retrieved_chunk_count: number
  message: string
  generator: 'extractive' | 'claude'
  indexed_document_count: number
  indexed_chunk_count: number
}

export interface AgentStep {
  name: string
  label: string
  ran: boolean
  status: string
  message: string
}

export interface DecisionReport {
  verified_facts: string[]
  retrieved_evidence: string[]
  predictions: string[]
  recommendations: string[]
}

export interface DecisionQueryResponse {
  status: 'answered' | 'insufficient_evidence'
  question: string
  active_specialists: string[]
  steps: AgentStep[]
  report: DecisionReport
  final_answer: string | null
  citations: Citation[]
  message: string
  synthesis_provider: string
}

export interface ModelMetrics {
  mae: number
  rmse: number
  r2: number | null
  n_train: number
  n_test: number
}

export interface CampaignRevenueModelStatus {
  use_case: string
  problem_type: string
  target: string
  features: string[]
  excluded_columns: string[]
  model_type: string
  status: 'trained' | 'insufficient_data'
  row_count: number
  minimum_required: number
  recommended_for_production: number
  message: string
  metrics: ModelMetrics | null
  baseline_metrics: ModelMetrics | null
  beats_baseline: boolean
  drivers: { feature: string; importance: number }[]
  feature_options: Record<string, string[]>
  prediction_available: boolean
  prediction_unavailable_reason: string
}

export interface RevenueEstimateInput {
  budget: number
  campaign_type: string
  project_type: string
  client_industry: string
}

export interface RevenueEstimate {
  estimate: number
  low: number
  high: number
  currency: 'USD'
}

export interface FeatureStatus {
  name: string
  available: boolean
  detail: string
}

export interface SystemStatus {
  app_name: string
  app_version: string
  environment: string
  database: string
  alembic_revision: string | null
  table_row_counts: Record<string, number>
  demo_row_counts: Record<string, number>
  duplicate_company_names: string[]
  etl: {
    ready: boolean
    message: string
    source_record_counts: Record<string, number>
  }
  features: FeatureStatus[]
}

export interface CurrentUser {
  id: number
  full_name: string
  email: string
  role: string
  is_active: boolean
}
