import { useCallback, useEffect, useState } from "react";
import { AlertTriangle, BarChart3, CheckCircle2, Crosshair, Target } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { ApiError, getModelPerformance } from "../api";
import type { EvaluationMetrics, ModelPerformance } from "../types";
import { formatNumber, formatPercent, formatScore } from "../utils/format";
import { Card, ErrorState, InfoNote, PageHeader, Spinner } from "../components/ui";

const tooltipStyle = {
  backgroundColor: "#0D1722",
  border: "1px solid #22364C",
  borderRadius: "8px",
  color: "#E8EFF7",
  fontSize: "12px",
};

function MetricsGrid({ metrics }: { metrics: EvaluationMetrics }) {
  const cards = [
    { label: "Precision", value: formatPercent(metrics.precision, 2), help: "Of flagged transactions, the share actually fraudulent." },
    { label: "Recall", value: formatPercent(metrics.recall, 2), help: "Of true fraud cases, the share detected." },
    { label: "F1 score", value: formatPercent(metrics.f1, 2), help: "Harmonic mean of precision and recall." },
    { label: "ROC-AUC", value: formatScore(metrics.roc_auc, 4), help: "Ranking performance across all thresholds." },
    { label: "PR-AUC", value: formatScore(metrics.pr_auc, 4), help: "Average precision; primary imbalanced-data metric." },
    { label: "Alert threshold", value: formatScore(metrics.threshold, 4), help: "Validation-selected score cutoff." },
  ];
  return (
    <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
      {cards.map((card) => (
        <div key={card.label} className="rounded-xl border border-line/80 bg-charcoal/40 p-4">
          <p className="text-[11px] font-semibold uppercase tracking-[0.12em] text-muted">{card.label}</p>
          <p className="mt-3 font-mono text-2xl font-semibold text-ink">{card.value}</p>
          <p className="mt-2 text-[11px] leading-5 text-slate-500">{card.help}</p>
        </div>
      ))}
    </div>
  );
}

function ConfusionPanel({ metrics }: { metrics: EvaluationMetrics }) {
  const matrix = metrics.confusion_matrix;
  const cells = [
    { label: "True negatives", value: matrix.true_negative, tone: "border-line bg-panel-raised/60 text-ink" },
    { label: "False positives", value: matrix.false_positive, tone: "border-amber/25 bg-amber-soft/60 text-amber-200" },
    { label: "False negatives", value: matrix.false_negative, tone: "border-danger/25 bg-danger-soft/60 text-red-200" },
    { label: "True positives", value: matrix.true_positive, tone: "border-signal/25 bg-signal-soft/60 text-signal-bright" },
  ];
  return (
    <div>
      <div className="grid grid-cols-2 gap-3">
        {cells.map((cell) => (
          <div key={cell.label} className={`rounded-xl border p-4 ${cell.tone}`}>
            <p className="text-[11px] font-medium uppercase tracking-[0.1em] opacity-75">{cell.label}</p>
            <p className="mt-2 font-mono text-2xl font-semibold">{formatNumber(cell.value)}</p>
          </div>
        ))}
      </div>
      <div className="mt-4 grid gap-2 sm:grid-cols-2">
        <p className="text-xs leading-5 text-muted">
          False positive rate <span className="font-mono text-slate-200">{formatPercent(metrics.false_positive_rate, 3)}</span>
        </p>
        <p className="text-xs leading-5 text-muted">
          False negative rate <span className="font-mono text-slate-200">{formatPercent(metrics.false_negative_rate, 2)}</span>
        </p>
        <p className="text-xs leading-5 text-muted">
          Fraud support <span className="font-mono text-slate-200">{formatNumber(metrics.support.fraud)}</span>
        </p>
        <p className="text-xs leading-5 text-muted">
          Legitimate support <span className="font-mono text-slate-200">{formatNumber(metrics.support.legitimate)}</span>
        </p>
      </div>
    </div>
  );
}

export default function PerformancePage() {
  const [performance, setPerformance] = useState<ModelPerformance | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [split, setSplit] = useState<"validation" | "test">("test");

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setPerformance(await getModelPerformance());
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : "Unable to load model performance.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  if (loading && !performance) {
    return (
      <>
        <PageHeader
          title="Model performance"
          description="Genuine validation and one-time test results bundled with the active model artifact."
        />
        <Spinner label="Loading model evaluation data" />
      </>
    );
  }

  if (error && !performance) {
    return (
      <>
        <PageHeader
          title="Model performance"
          description="Genuine validation and one-time test results bundled with the active model artifact."
        />
        <ErrorState message={error} onRetry={() => void load()} />
      </>
    );
  }

  if (!performance) return null;

  const metrics = performance[split];
  const comparison = [...performance.comparison].sort((a, b) => b.pr_auc - a.pr_auc);
  const bestPrAuc = comparison.length > 0 ? Math.max(...comparison.map((item) => item.pr_auc)) : 0;

  return (
    <>
      <PageHeader
        title="Model performance"
        description="Genuine metrics from the active artifact. The test partition was evaluated once after model and threshold selection."
      >
        <div className="inline-flex rounded-lg border border-line bg-panel p-1" role="group" aria-label="Evaluation split">
          {(["validation", "test"] as const).map((option) => (
            <button
              key={option}
              type="button"
              onClick={() => setSplit(option)}
              className={`rounded-md px-3 py-1.5 text-xs font-medium capitalize transition-colors ${
                split === option ? "bg-accent-soft text-accent-bright" : "text-muted hover:text-ink"
              }`}
              aria-pressed={split === option}
            >
              {option}
            </button>
          ))}
        </div>
      </PageHeader>

      {error && (
        <div className="mb-5">
          <ErrorState message={error} onRetry={() => void load()} />
        </div>
      )}

      <div className="mb-5 flex flex-wrap items-center gap-3 text-xs text-muted">
        <span className="inline-flex items-center gap-1.5 rounded-full border border-line bg-panel px-3 py-1.5">
          <Target className="h-3.5 w-3.5 text-accent-bright" aria-hidden="true" />
          Model <span className="font-mono text-slate-200">v{performance.model_version}</span>
        </span>
        <span className="inline-flex items-center gap-1.5 rounded-full border border-line bg-panel px-3 py-1.5">
          <Crosshair className="h-3.5 w-3.5 text-amber" aria-hidden="true" />
          {metrics.support.fraud} fraud cases in {split}
        </span>
        <span className="inline-flex items-center gap-1.5 rounded-full border border-line bg-panel px-3 py-1.5">
          <CheckCircle2 className="h-3.5 w-3.5 text-accent-bright" aria-hidden="true" />
          Accuracy {formatPercent(metrics.accuracy, 3)}
        </span>
      </div>

      <MetricsGrid metrics={metrics} />

      <div className="mt-5 grid gap-5 xl:grid-cols-2">
        <Card title={`Confusion matrix — ${split}`} eyebrow="Operating threshold">
          <ConfusionPanel metrics={metrics} />
          <div className="mt-4">
            <InfoNote>
              At a threshold of {formatScore(metrics.threshold, 4)}, false negatives are missed fraud
              cases and false positives create review alerts. The relative operational cost is not
              encoded as a real bank loss model.
            </InfoNote>
          </div>
        </Card>

        <Card title="Probability calibration" eyebrow="Score reliability">
          <div className="grid gap-3 sm:grid-cols-3">
            <div className="rounded-xl border border-line bg-charcoal/40 p-4">
              <p className="text-[11px] font-semibold uppercase tracking-[0.1em] text-muted">Brier score</p>
              <p className="mt-2 font-mono text-xl font-semibold text-ink">
                {formatScore(metrics.calibration.brier_score, 4)}
              </p>
            </div>
            <div className="rounded-xl border border-line bg-charcoal/40 p-4">
              <p className="text-[11px] font-semibold uppercase tracking-[0.1em] text-muted">Log loss</p>
              <p className="mt-2 font-mono text-xl font-semibold text-ink">
                {formatScore(metrics.calibration.log_loss, 4)}
              </p>
            </div>
            <div className="rounded-xl border border-line bg-charcoal/40 p-4">
              <p className="text-[11px] font-semibold uppercase tracking-[0.1em] text-muted">ECE</p>
              <p className="mt-2 font-mono text-xl font-semibold text-ink">
                {formatScore(metrics.calibration.expected_calibration_error, 4)}
              </p>
            </div>
          </div>
          <div className="mt-4">
            <InfoNote>
              Calibration was measured but no post-hoc calibrator was applied. The API therefore
              presents scores as uncalibrated model outputs, not literal real-world fraud
              probabilities. {metrics.calibration.interpretation}
            </InfoNote>
          </div>
        </Card>
      </div>

      <Card
        title="Validation model comparison"
        eyebrow="Experiment selection"
        className="mt-5"
      >
        {comparison.length === 0 ? (
          <p className="text-sm text-muted">No comparison records are bundled with this artifact.</p>
        ) : (
          <>
            <div className="mb-4 flex items-center gap-2 text-xs text-muted">
              <BarChart3 className="h-3.5 w-3.5 text-accent-bright" aria-hidden="true" />
              All experiments were selected using training and validation data only. Test results
              were not used for this ranking.
            </div>
            <div className="h-[380px]">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart
                  data={comparison}
                  layout="vertical"
                  margin={{ top: 4, right: 24, left: 8, bottom: 4 }}
                  barGap={2}
                >
                  <CartesianGrid strokeDasharray="3 3" stroke="#22364C" horizontal={false} />
                  <XAxis
                    type="number"
                    domain={[0, 1]}
                    tick={{ fill: "#8CA1B7", fontSize: 11 }}
                    tickLine={false}
                    axisLine={false}
                  />
                  <YAxis
                    type="category"
                    dataKey="experiment"
                    width={210}
                    tick={{ fill: "#C5D4E4", fontSize: 11 }}
                    tickLine={false}
                    axisLine={false}
                  />
                  <Tooltip
                    contentStyle={tooltipStyle}
                    formatter={(value) => [
                      typeof value === "number" ? value.toFixed(4) : String(value),
                      "",
                    ]}
                  />
                  <Legend wrapperStyle={{ color: "#8CA1B7", fontSize: 12 }} />
                  <Bar dataKey="pr_auc" name="PR-AUC" fill="#3B82F6" radius={[0, 3, 3, 0]} />
                  <Bar dataKey="f1" name="F1" fill="#8CA1B7" radius={[0, 3, 3, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
            <div className="mt-4 flex items-start gap-2.5 rounded-lg border border-line/80 bg-charcoal/40 px-4 py-3 text-xs leading-5 text-muted">
              <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-amber" aria-hidden="true" />
              <p>
                Validation differences between the strongest experiments are small relative to the
                71 fraud cases in the test partition. Treat rankings as experimental evidence, not
                definitive production superiority. Highest observed validation PR-AUC:{" "}
                <span className="font-mono text-slate-200">{formatScore(bestPrAuc, 4)}</span>.
              </p>
            </div>
          </>
        )}
      </Card>

      <p className="mt-4 text-[11px] leading-5 text-slate-500">{performance.evaluation_policy}</p>
    </>
  );
}