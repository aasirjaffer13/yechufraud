import type {
  AnalyticsSummary,
  ApiErrorBody,
  BatchPredictionResponse,
  Explanation,
  Health,
  ModelInfo,
  ModelPerformance,
  Prediction,
  PredictionList,
  TransactionPayload,
} from "./types";

export const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || "http://localhost:8000"
).replace(/\/$/, "");

export class ApiError extends Error {
  status: number;
  code: string;
  details: unknown;

  constructor(message: string, status: number, code = "request_failed", details: unknown = null) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.details = details;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      ...init,
      headers: {
        "Content-Type": "application/json",
        ...(init?.headers ?? {}),
      },
    });
  } catch {
    throw new ApiError(
      `Cannot reach the YechuFraud API at ${API_BASE_URL}. Confirm the backend is running.`,
      0,
      "network_error",
    );
  }

  let body: unknown = null;
  const text = await response.text();
  if (text) {
    try {
      body = JSON.parse(text);
    } catch {
      body = null;
    }
  }

  if (!response.ok) {
    const errorBody = body as ApiErrorBody | null;
    throw new ApiError(
      errorBody?.error?.message || `Request failed with status ${response.status}.`,
      response.status,
      errorBody?.error?.code || "request_failed",
      errorBody?.error?.details ?? null,
    );
  }
  return body as T;
}

export function getHealth(): Promise<Health> {
  return request<Health>("/health");
}

export function getAnalyticsSummary(): Promise<AnalyticsSummary> {
  return request<AnalyticsSummary>("/analytics/summary");
}

export function getModelInfo(): Promise<ModelInfo> {
  return request<ModelInfo>("/model/info");
}

export function getModelPerformance(): Promise<ModelPerformance> {
  return request<ModelPerformance>("/model/performance");
}

export function predictTransaction(payload: TransactionPayload): Promise<Prediction> {
  return request<Prediction>("/predict", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function predictBatch(transactions: TransactionPayload[]): Promise<BatchPredictionResponse> {
  return request<BatchPredictionResponse>("/predict/batch", {
    method: "POST",
    body: JSON.stringify({ transactions }),
  });
}

export interface TransactionQuery {
  limit?: number;
  offset?: number;
  prediction?: boolean | null;
  riskCategory?: string | null;
  search?: string | null;
}

export function getTransactions(query: TransactionQuery = {}): Promise<PredictionList> {
  const params = new URLSearchParams();
  params.set("limit", String(query.limit ?? 20));
  params.set("offset", String(query.offset ?? 0));
  if (query.prediction !== null && query.prediction !== undefined) {
    params.set("prediction", String(query.prediction));
  }
  if (query.riskCategory) params.set("risk_category", query.riskCategory);
  if (query.search?.trim()) params.set("search", query.search.trim());
  return request<PredictionList>(`/transactions?${params.toString()}`);
}

export function getExplanation(transactionId: number): Promise<Explanation> {
  return request<Explanation>(`/explain/${transactionId}`);
}