import { FormEvent, useMemo, useState } from "react";
import { Bot, CircleDot, Eraser, Gauge, Info, Send, ShieldAlert } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { ApiError, predictTransaction } from "../api";
import type { Prediction, TransactionPayload } from "../types";
import {
  cn,
  compactId,
  featureLabel,
  formatDateTime,
  formatPercent,
  formatScore,
  riskDescriptions,
  riskLabels,
} from "../utils/format";
import { Card, ErrorState, InfoNote, PageHeader, PredictionBadge, RiskBadge } from "../components/ui";
import { PCA_ABS_MAX, TIME_AMOUNT_MAX, validateField } from "../utils/validation";

const V_FEATURES = Array.from({ length: 28 }, (_, index) => `v${index + 1}`);
const FEATURE_KEYS = ["time", ...V_FEATURES, "amount"] as const;
type FeatureKey = (typeof FEATURE_KEYS)[number];

function neutralValues(): Record<FeatureKey, string> {
  return Object.fromEntries(FEATURE_KEYS.map((key) => [key, "0"])) as Record<FeatureKey, string>;
}

type FieldErrors = Partial<Record<FeatureKey, string>>;

const chartTooltipStyle = {
  backgroundColor: "#0D1722",
  border: "1px solid #22364C",
  borderRadius: "8px",
  color: "#E8EFF7",
  fontSize: "12px",
};

export default function AnalyzePage() {
  const [values, setValues] = useState<Record<FeatureKey, string>>(neutralValues);
  const [result, setResult] = useState<Prediction | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [fieldErrors, setFieldErrors] = useState<FieldErrors>({});
  const [validationSummary, setValidationSummary] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const isDirty = result !== null || FEATURE_KEYS.some((key) => values[key] !== "0");

  const topContributions = useMemo(
    () =>
      (result?.explanation ?? [])
        .slice(0, 10)
        .map((item) => ({ ...item, label: featureLabel(item.feature) })),
    [result],
  );

  function updateField(key: FeatureKey, value: string) {
    setValues((current) => ({ ...current, [key]: value }));
    if (fieldErrors[key]) {
      setFieldErrors((current) => {
        const next = { ...current };
        delete next[key];
        return next;
      });
    }
    if (validationSummary) setValidationSummary(null);
  }

  function resetForm() {
    if (isDirty && !window.confirm("Clear all entered features and the current prediction?")) {
      return;
    }
    setValues(neutralValues());
    setResult(null);
    setError(null);
    setFieldErrors({});
    setValidationSummary(null);
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setValidationSummary(null);

    const payload = {
      transaction_timestamp: new Date().toISOString(),
    } as TransactionPayload;
    const nextErrors: FieldErrors = {};
    let firstInvalid: FeatureKey | null = null;

    for (const key of FEATURE_KEYS) {
      const message = validateField(key, values[key]);
      if (message) {
        nextErrors[key] = message;
        firstInvalid ??= key;
      } else {
        payload[key] = Number(values[key].trim());
      }
    }

    if (firstInvalid) {
      const errorCount = Object.keys(nextErrors).length;
      setFieldErrors(nextErrors);
      setValidationSummary(
        `Fix ${errorCount} highlighted ${errorCount === 1 ? "field" : "fields"} before submitting.`,
      );
      document.getElementById(`feature-${firstInvalid}`)?.focus();
      return;
    }

    setFieldErrors({});
    setSubmitting(true);
    try {
      const prediction = await predictTransaction(payload);
      setResult(prediction);
      window.scrollTo({ top: 0, behavior: "smooth" });
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : "The prediction request failed.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <>
      <PageHeader
        title="Transaction analysis"
        description="Enter all model features to produce a fraud score, risk band, and local SHAP explanation. Inputs are sent to the API and are not stored as raw records."
      />

      {error && (
        <div className="mb-5">
          <ErrorState message={error} />
        </div>
      )}

      <div className="grid gap-5 xl:grid-cols-12">
        <Card
          title="Transaction features"
          eyebrow="Model input"
          className="xl:col-span-7"
          action={
            <button type="button" onClick={resetForm} className="button-secondary px-3 py-2 text-xs">
              <Eraser className="h-3.5 w-3.5" aria-hidden="true" />
              Reset
            </button>
          }
        >
          <form onSubmit={handleSubmit} noValidate aria-busy={submitting}>
            <InfoNote>
              Neutral zeros are only a starting point for manual entry; replace them with the
              transaction’s actual values. The API rejects missing fields, extra fields, non-finite
              numbers, and negative time or amount.
            </InfoNote>

            {validationSummary && (
              <div
                role="alert"
                className="mt-4 rounded-lg border border-danger/30 bg-danger-soft/50 px-4 py-3 text-xs leading-5 text-red-200"
              >
                {validationSummary}
              </div>
            )}

            <div className="mt-5 grid gap-4 sm:grid-cols-2">
              <div>
                <label htmlFor="feature-time" className="field-label">
                  Time <span className="normal-case tracking-normal text-slate-500">· elapsed seconds</span>
                </label>
                <input
                  id="feature-time"
                  className={cn("field", fieldErrors.time && "field-invalid")}
                  type="number"
                  inputMode="decimal"
                  step="any"
                  min="0"
                  max={TIME_AMOUNT_MAX}
                  required
                  value={values.time}
                  onChange={(event) => updateField("time", event.target.value)}
                  aria-invalid={Boolean(fieldErrors.time)}
                  aria-describedby={fieldErrors.time ? "feature-time-error" : "time-help"}
                />
                {fieldErrors.time ? (
                  <p id="feature-time-error" className="mt-1.5 text-[11px] text-red-300">
                    {fieldErrors.time}
                  </p>
                ) : (
                  <p id="time-help" className="mt-1.5 text-[11px] text-slate-500">
                    Relative to the dataset’s first transaction.
                  </p>
                )}
              </div>
              <div>
                <label htmlFor="feature-amount" className="field-label">
                  Amount <span className="normal-case tracking-normal text-slate-500">· source units</span>
                </label>
                <input
                  id="feature-amount"
                  className={cn("field", fieldErrors.amount && "field-invalid")}
                  type="number"
                  inputMode="decimal"
                  step="any"
                  min="0"
                  max={TIME_AMOUNT_MAX}
                  required
                  value={values.amount}
                  onChange={(event) => updateField("amount", event.target.value)}
                  aria-invalid={Boolean(fieldErrors.amount)}
                  aria-describedby={fieldErrors.amount ? "feature-amount-error" : "amount-help"}
                />
                {fieldErrors.amount ? (
                  <p id="feature-amount-error" className="mt-1.5 text-[11px] text-red-300">
                    {fieldErrors.amount}
                  </p>
                ) : (
                  <p id="amount-help" className="mt-1.5 text-[11px] text-slate-500">
                    Enter the raw transaction amount.
                  </p>
                )}
              </div>
            </div>

            <div className="mt-6 border-t border-line/70 pt-5">
              <div className="mb-4 flex items-baseline justify-between gap-4">
                <h3 className="text-sm font-semibold text-ink">Anonymized PCA features</h3>
                <span className="font-mono text-[11px] text-slate-500">V1–V28 · required</span>
              </div>
              <div className="grid grid-cols-2 gap-x-3 gap-y-4 sm:grid-cols-4">
                {V_FEATURES.map((key) => (
                  <div key={key}>
                    <label htmlFor={`feature-${key}`} className="field-label">
                      {key.toUpperCase()}
                    </label>
                    <input
                      id={`feature-${key}`}
                      className={cn("field px-2.5", fieldErrors[key as FeatureKey] && "field-invalid")}
                      type="number"
                      inputMode="decimal"
                      step="any"
                      min={-PCA_ABS_MAX}
                      max={PCA_ABS_MAX}
                      required
                      value={values[key as FeatureKey]}
                      onChange={(event) => updateField(key as FeatureKey, event.target.value)}
                      aria-invalid={Boolean(fieldErrors[key as FeatureKey])}
                      aria-describedby={
                        fieldErrors[key as FeatureKey] ? `feature-${key}-error` : undefined
                      }
                    />
                    {fieldErrors[key as FeatureKey] && (
                      <p id={`feature-${key}-error`} className="mt-1.5 text-[11px] leading-4 text-red-300">
                        {fieldErrors[key as FeatureKey]}
                      </p>
                    )}
                  </div>
                ))}
              </div>
            </div>

            <div className="mt-6 flex flex-col gap-3 border-t border-line/70 pt-5 sm:flex-row sm:items-center sm:justify-between">
              <p className="text-xs leading-5 text-muted">
                30 inputs will be validated and scored by model v1.0.0.
              </p>
              <button type="submit" className="button-primary sm:w-auto" disabled={submitting}>
                <Send className="h-4 w-4" aria-hidden="true" />
                {submitting ? "Scoring transaction…" : "Analyze transaction"}
              </button>
            </div>
          </form>
        </Card>

        <div className="space-y-5 xl:col-span-5" aria-live="polite">
          {!result ? (
            <Card title="Prediction result" eyebrow="Awaiting input">
              <div className="flex min-h-[380px] flex-col items-center justify-center rounded-xl border border-dashed border-line bg-charcoal/40 px-6 text-center">
                <span className="mb-4 rounded-full border border-line bg-panel p-3 text-accent-bright" aria-hidden="true">
                  <Gauge className="h-5 w-5" />
                </span>
                <h3 className="text-sm font-semibold text-ink">No transaction scored yet</h3>
                <p className="mt-2 max-w-xs text-sm leading-6 text-muted">
                  Complete the feature form and submit it. The score, risk band, alert decision, and
                  feature contributions will appear here.
                </p>
              </div>
            </Card>
          ) : (
            <>
              <Card
                title="Prediction result"
                eyebrow={compactId(result.id)}
                action={<RiskBadge category={result.risk_category} />}
              >
                <div className="grid grid-cols-2 gap-4">
                  <div className="rounded-xl border border-line bg-charcoal/50 p-4">
                    <p className="text-[11px] font-medium uppercase tracking-[0.12em] text-muted">Fraud score</p>
                    <p className="mt-2 font-mono text-3xl font-semibold text-ink">
                      {formatPercent(result.fraud_probability, 2)}
                    </p>
                    <p className="mt-2 font-mono text-[11px] text-slate-500">
                      raw {formatScore(result.fraud_probability, 5)}
                    </p>
                  </div>
                  <div className="rounded-xl border border-line bg-charcoal/50 p-4">
                    <p className="text-[11px] font-medium uppercase tracking-[0.12em] text-muted">Alert decision</p>
                    <div className="mt-3">
                      <PredictionBadge prediction={result.prediction} />
                    </div>
                    <p className="mt-3 text-xs leading-5 text-muted">{riskDescriptions[result.risk_category]}</p>
                  </div>
                </div>

                <div className="mt-4 h-2 overflow-hidden rounded-full bg-panel-raised">
                  <div
                    className="h-full rounded-full bg-accent"
                    style={{ width: `${Math.min(100, Math.max(0, result.fraud_probability * 100))}%` }}
                  />
                </div>

                <dl className="mt-5 grid gap-3 border-t border-line/70 pt-4 text-xs sm:grid-cols-2">
                  <div className="flex items-center gap-2 text-muted">
                    <CircleDot className="h-3.5 w-3.5" aria-hidden="true" />
                    <dt>Risk band</dt>
                    <dd className="ml-auto font-medium text-slate-200">{riskLabels[result.risk_category]}</dd>
                  </div>
                  <div className="flex items-center gap-2 text-muted">
                    <Bot className="h-3.5 w-3.5" aria-hidden="true" />
                    <dt>Model version</dt>
                    <dd className="ml-auto font-mono text-slate-200">v{result.model_version}</dd>
                  </div>
                  <div className="flex items-center gap-2 text-muted sm:col-span-2">
                    <ShieldAlert className="h-3.5 w-3.5" aria-hidden="true" />
                    <dt>Recorded</dt>
                    <dd className="ml-auto text-slate-200">{formatDateTime(result.created_at)}</dd>
                  </div>
                </dl>
              </Card>

              <Card title="Why this score?" eyebrow="Local SHAP contributions">
                {topContributions.length > 0 ? (
                  <>
                    <p className="mb-4 text-xs leading-5 text-muted">
                      Top 10 feature contributions toward the fraud class, in log-odds units.
                      Amber pushes the score up; cyan pushes it down.
                    </p>
                    <div className="h-[300px]">
                      <ResponsiveContainer width="100%" height="100%">
                        <BarChart
                          data={topContributions}
                          layout="vertical"
                          margin={{ top: 0, right: 16, left: 2, bottom: 0 }}
                        >
                          <CartesianGrid strokeDasharray="3 3" stroke="#22364C" horizontal={false} />
                          <XAxis
                            type="number"
                            tick={{ fill: "#8CA1B7", fontSize: 11 }}
                            tickLine={false}
                            axisLine={false}
                            tickFormatter={(value: number) => value.toFixed(2)}
                          />
                          <YAxis
                            type="category"
                            dataKey="label"
                            width={108}
                            tick={{ fill: "#C5D4E4", fontSize: 11 }}
                            tickLine={false}
                            axisLine={false}
                          />
                          <ReferenceLine x={0} stroke="#8CA1B7" />
                          <Tooltip
                            contentStyle={chartTooltipStyle}
                            formatter={(value) => [
                              typeof value === "number" ? value.toFixed(4) : String(value),
                              "SHAP log-odds",
                            ]}
                          />
                          <Bar dataKey="contribution" radius={[0, 3, 3, 0]}>
                            {topContributions.map((entry) => (
                              <Cell
                                key={entry.feature}
                                fill={entry.contribution >= 0 ? "#D89A3D" : "#21B8CC"}
                              />
                            ))}
                          </Bar>
                        </BarChart>
                      </ResponsiveContainer>
                    </div>
                  </>
                ) : (
                  <p className="text-sm text-muted">No explanation was returned for this prediction.</p>
                )}
              </Card>
            </>
          )}

          <div className="flex items-start gap-2.5 rounded-xl border border-line/70 bg-panel px-4 py-3 text-xs leading-5 text-muted">
            <Info className="mt-0.5 h-3.5 w-3.5 shrink-0 text-signal-bright" aria-hidden="true" />
            <p>
              Scores are uncalibrated model outputs, not real-world fraud probabilities. SHAP
              contributions describe model behavior on this input and do not prove causation.
            </p>
          </div>
        </div>
      </div>
    </>
  );
}