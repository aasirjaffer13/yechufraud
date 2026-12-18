export type RiskCategory = "low" | "medium" | "high";

export interface FeatureContribution {
  feature: string;
  contribution: number;
  direction: "increases_risk" | "decreases_risk";
}

export interface Prediction {
  id: number;
  transaction_timestamp: string;
  prediction: boolean;
  fraud_probability: number;
  risk_category: RiskCategory;
  model_version: string;
  created_at: string;
  explanation?: FeatureContribution[] | null;
}

export interface PredictionList {
  items: Prediction[];
  total: number;
  limit: number;
  offset: number;
}

export interface BatchPredictionResponse {
  count: number;
  predictions: Prediction[];
}

export interface RiskCount {
  category: RiskCategory;
  count: number;
}

export interface ActivityPoint {
  date: string;
  total: number;
  fraud: number;
  average_probability: number;
}

export interface AnalyticsSummary {
  total_transactions: number;
  potential_fraud_count: number;
  legitimate_count: number;
  average_fraud_probability: number;
  risk_distribution: RiskCount[];
  recent_predictions: Prediction[];
  activity: ActivityPoint[];
  model_version: string;
}

export interface ReliabilityRow {
  count: number;
  mean_predicted_probability: number;
  observed_fraud_rate: number;
}

export interface CalibrationMetrics {
  brier_score: number;
  log_loss: number;
  expected_calibration_error: number;
  reliability_table: ReliabilityRow[];
  interpretation: string;
}

export interface ConfusionMatrix {
  true_negative: number;
  false_positive: number;
  false_negative: number;
  true_positive: number;
}

export interface EvaluationMetrics {
  threshold: number;
  accuracy: number;
  precision: number;
  recall: number;
  f1: number;
  roc_auc: number;
  pr_auc: number;
  balanced_accuracy: number;
  false_positive_rate: number;
  false_negative_rate: number;
  confusion_matrix: ConfusionMatrix;
  support: { legitimate: number; fraud: number };
  calibration: CalibrationMetrics;
}

export interface ModelComparisonRow {
  experiment: string;
  stage: string;
  pr_auc: number;
  roc_auc: number;
  precision: number;
  recall: number;
  f1: number;
  threshold: number;
}

export interface ModelPerformance {
  model_version: string;
  validation: EvaluationMetrics;
  test: EvaluationMetrics;
  comparison: ModelComparisonRow[];
  evaluation_policy: string;
}

export interface GlobalExplanation {
  features: string[];
  mean_absolute_shap: Record<string, number>;
  mean_signed_shap: Record<string, number>;
  units: string;
  caveat: string;
  sample?: {
    rows: number;
    fraud_rows: number;
    legitimate_rows: number;
    source: string;
  };
}

export interface ModelInfo {
  model_name: string;
  model_version: string;
  model_type: string;
  features: string[];
  feature_count: number;
  prediction_threshold: number;
  risk_thresholds: { medium: number; high: number };
  probability_calibrated: boolean;
  probability_note: string;
  global_explanation: GlobalExplanation;
  training_config: Record<string, unknown>;
}

export interface Explanation {
  transaction_id: number;
  transaction_timestamp: string;
  created_at: string;
  model_version: string;
  prediction: boolean;
  fraud_probability: number;
  risk_category: RiskCategory;
  base_value_log_odds: number;
  units: string;
  contributions: FeatureContribution[];
  caveat: string;
}

export interface Health {
  status: "healthy" | "degraded" | "unhealthy";
  model_loaded: boolean;
  database_connected: boolean;
  database_initialized: boolean;
  model_version: string;
  environment: string;
}

export interface ApiErrorBody {
  error?: {
    code?: string;
    message?: string;
    details?: unknown;
  };
}

export interface TransactionPayload {
  [key: string]: number | string;
  time: number;
  amount: number;
  transaction_timestamp: string;
}
