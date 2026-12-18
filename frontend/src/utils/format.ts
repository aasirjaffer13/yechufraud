import type { RiskCategory } from "../types";

export function cn(...values: Array<string | false | null | undefined>): string {
  return values.filter(Boolean).join(" ");
}

export function formatNumber(value: number): string {
  return new Intl.NumberFormat("en-US").format(value);
}

export function formatPercent(value: number, digits = 1): string {
  return `${(value * 100).toFixed(digits)}%`;
}

export function formatScore(value: number, digits = 3): string {
  return value.toFixed(digits);
}

export function formatDateTime(value: string): string {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return new Intl.DateTimeFormat("en-US", {
    year: "numeric",
    month: "short",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  }).format(date);
}

export function compactId(value: number): string {
  return `TXN-${String(value).padStart(5, "0")}`;
}

export function featureLabel(feature: string): string {
  if (feature === "Time") return "Elapsed time";
  if (feature === "Amount") return "Transaction amount";
  if (/^V\d+$/.test(feature)) return `PCA ${feature}`;
  return feature;
}

export const riskLabels: Record<RiskCategory, string> = {
  low: "Low risk",
  medium: "Medium risk",
  high: "High risk",
};

export const riskStyles: Record<RiskCategory, string> = {
  low: "border-signal/30 bg-signal-soft text-signal-bright",
  medium: "border-amber/30 bg-amber-soft text-amber-300",
  high: "border-danger/30 bg-danger-soft text-red-300",
};

export const riskBarColors: Record<RiskCategory, string> = {
  low: "#21B8CC",
  medium: "#D89A3D",
  high: "#D96B6B",
};

export const riskDescriptions: Record<RiskCategory, string> = {
  low: "Score is below half of the validation-selected alert threshold.",
  medium: "Score is in the review band below the alert threshold. Not flagged as fraud.",
  high: "Score meets or exceeds the validation-selected alert threshold.",
};