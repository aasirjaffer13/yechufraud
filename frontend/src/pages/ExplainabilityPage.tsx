import { FormEvent, useCallback, useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { BrainCircuit, Info, Search, ShieldQuestion } from "lucide-react";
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
import { ApiError, getExplanation, getModelInfo, getTransactions } from "../api";
import type { Explanation, FeatureContribution, ModelInfo, Prediction } from "../types";
import {
  compactId,
  featureLabel,
  formatDateTime,
  formatPercent,
  formatScore,
} from "../utils/format";
import {
  Card,
  EmptyState,
  ErrorState,
  InfoNote,
  PageHeader,
  PredictionBadge,
  RiskBadge,
  Spinner,
} from "../components/ui";

const chartTooltipStyle = {
  backgroundColor: "#0D1722",
  border: "1px solid #22364C",
  borderRadius: "8px",
  color: "#E8EFF7",
  fontSize: "12px",
};

function ContributionChart({ contributions }: { contributions: FeatureContribution[] }) {
  const labeled = contributions.map((entry) => ({
    ...entry,
    label: featureLabel(entry.feature),
  }));
  return (
    <div className="h-[360px]">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart
          data={labeled}
          layout="vertical"
          margin={{ top: 0, right: 22, left: 4, bottom: 0 }}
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
            width={112}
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
            {contributions.map((entry) => (
              <Cell key={entry.feature} fill={entry.contribution >= 0 ? "#D89A3D" : "#21B8CC"} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

export default function ExplainabilityPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [modelInfo, setModelInfo] = useState<ModelInfo | null>(null);
  const [recent, setRecent] = useState<Prediction[]>([]);
  const [explanation, setExplanation] = useState<Explanation | null>(null);
  const [selectedId, setSelectedId] = useState("");
  const [globalError, setGlobalError] = useState<string | null>(null);
  const [localError, setLocalError] = useState<string | null>(null);
  const [loadingGlobal, setLoadingGlobal] = useState(true);
  const [loadingLocal, setLoadingLocal] = useState(false);

  const loadLocal = useCallback(async (id: number) => {
    if (!Number.isInteger(id) || id <= 0) {
      setLocalError("Enter a positive integer transaction ID.");
      return;
    }
    setLoadingLocal(true);
    setLocalError(null);
    try {
      setExplanation(await getExplanation(id));
      setSelectedId(String(id));
      setSearchParams({ transaction: String(id) }, { replace: true });
    } catch (caught) {
      setExplanation(null);
      setLocalError(
        caught instanceof ApiError
          ? caught.status === 404
            ? `No stored prediction with ID ${id} was found.`
            : caught.message
          : "Unable to load the transaction explanation.",
      );
    } finally {
      setLoadingLocal(false);
    }
  }, [setSearchParams]);

  useEffect(() => {
    let cancelled = false;
    async function load() {
      setLoadingGlobal(true);
      setGlobalError(null);
      try {
        const [info, history] = await Promise.all([
          getModelInfo(),
          getTransactions({ limit: 12 }),
        ]);
        if (cancelled) return;
        setModelInfo(info);
        setRecent(history.items);
        const requested = Number(searchParams.get("transaction"));
        if (Number.isInteger(requested) && requested > 0) {
          void loadLocal(requested);
        }
      } catch (caught) {
        if (!cancelled) {
          setGlobalError(
            caught instanceof ApiError ? caught.message : "Unable to load explanation data.",
          );
        }
      } finally {
        if (!cancelled) setLoadingGlobal(false);
      }
    }
    void load();
    return () => {
      cancelled = true;
    };
    // The initial transaction query is consumed once on page load.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  function handleSearch(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void loadLocal(Number(selectedId));
  }

  if (loadingGlobal && !modelInfo) {
    return (
      <>
        <PageHeader
          title="Explainability"
          description="Global SHAP importance and local, prediction-level feature contributions from the active model."
        />
        <Spinner label="Loading explainability data" />
      </>
    );
  }

  if (globalError && !modelInfo) {
    return (
      <>
        <PageHeader
          title="Explainability"
          description="Global SHAP importance and local, prediction-level feature contributions from the active model."
        />
        <ErrorState message={globalError} />
      </>
    );
  }

  if (!modelInfo) return null;

  const globalData = Object.entries(modelInfo.global_explanation.mean_absolute_shap)
    .slice(0, 15)
    .map(([feature, value]) => ({ feature, label: featureLabel(feature), value }));
  const topLocal = (explanation?.contributions ?? []).slice(0, 10);

  return (
    <>
      <PageHeader
        title="Explainability"
        description="Understand which model inputs raise or lower a fraud score. SHAP explains model behavior, not causal real-world effects."
      />

      <div className="grid gap-5 xl:grid-cols-2">
        <Card title="Global feature importance" eyebrow="Validation-sample SHAP">
          {globalData.length === 0 ? (
            <EmptyState
              title="No global importance available"
              description="The active artifact does not contain global SHAP data."
            />
          ) : (
            <>
              <div className="mb-3 flex items-center gap-2 text-xs text-muted">
                <BrainCircuit className="h-3.5 w-3.5 text-accent-bright" aria-hidden="true" />
                Mean absolute SHAP value across{" "}
                {modelInfo.global_explanation.sample
                  ? `${modelInfo.global_explanation.sample.rows.toLocaleString()} validation transactions`
                  : "the explanation sample"}
                .
              </div>
              <div className="h-[420px]">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart
                    data={[...globalData].reverse()}
                    layout="vertical"
                    margin={{ top: 4, right: 20, left: 4, bottom: 4 }}
                  >
                    <CartesianGrid strokeDasharray="3 3" stroke="#22364C" horizontal={false} />
                    <XAxis
                      type="number"
                      tick={{ fill: "#8CA1B7", fontSize: 11 }}
                      tickLine={false}
                      axisLine={false}
                      tickFormatter={(value: number) => value.toFixed(3)}
                    />
                    <YAxis
                      type="category"
                      dataKey="label"
                      width={112}
                      tick={{ fill: "#C5D4E4", fontSize: 11 }}
                      tickLine={false}
                      axisLine={false}
                    />
                    <Tooltip
                      contentStyle={chartTooltipStyle}
                      formatter={(value) => [
                        typeof value === "number" ? value.toFixed(4) : String(value),
                        "Mean |SHAP| log-odds",
                      ]}
                    />
                    <Bar dataKey="value" fill="#3B82F6" radius={[0, 3, 3, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
              <div className="mt-4">
                <InfoNote>{modelInfo.global_explanation.caveat}</InfoNote>
              </div>
            </>
          )}
        </Card>

        <div className="space-y-5">
          <Card title="Local transaction explanation" eyebrow="Stored prediction">
            <form onSubmit={handleSearch} className="flex flex-col gap-2 sm:flex-row">
              <div className="relative flex-1">
                <Search
                  className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-500"
                  aria-hidden="true"
                />
                <label htmlFor="explain-id" className="sr-only">
                  Transaction ID
                </label>
                <input
                  id="explain-id"
                  className="field pl-9"
                  type="number"
                  min="1"
                  step="1"
                  placeholder="Transaction ID, e.g. 12"
                  value={selectedId}
                  onChange={(event) => setSelectedId(event.target.value)}
                />
              </div>
              <button type="submit" className="button-primary" disabled={loadingLocal}>
                Explain
              </button>
            </form>

            {localError && (
              <div className="mt-4">
                <ErrorState message={localError} />
              </div>
            )}

            {recent.length > 0 && (
              <div className="mt-5">
                <p className="mb-2 text-[11px] font-semibold uppercase tracking-[0.12em] text-muted">
                  Recent scored transactions
                </p>
                <div className="flex flex-wrap gap-2">
                  {recent.map((item) => (
                    <button
                      key={item.id}
                      type="button"
                      onClick={() => void loadLocal(item.id)}
                      className={`rounded-md border px-2.5 py-1.5 font-mono text-[11px] transition-colors ${
                        explanation?.transaction_id === item.id
                          ? "border-accent/40 bg-accent-soft text-accent-bright"
                          : "border-line bg-charcoal/50 text-slate-400 hover:border-slate-500 hover:text-ink"
                      }`}
                    >
                      {compactId(item.id)}
                    </button>
                  ))}
                </div>
              </div>
            )}
          </Card>

          {!explanation ? (
            <Card title="Prediction explanation" eyebrow="Awaiting selection">
              <EmptyState
                title="Select a scored transaction"
                description={
                  recent.length === 0
                    ? "No prediction history exists yet. Analyze a transaction first, then return here to inspect its SHAP contributions."
                    : "Choose a recent transaction above or enter its ID to inspect the stored feature contributions."
                }
              />
            </Card>
          ) : (
            <Card
              title="Feature contributions"
              eyebrow={compactId(explanation.transaction_id)}
              action={<RiskBadge category={explanation.risk_category} />}
            >
              {loadingLocal ? (
                <Spinner label="Loading explanation" />
              ) : (
                <>
                  <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
                    <div className="rounded-lg border border-line bg-charcoal/40 p-3">
                      <p className="text-[10px] font-medium uppercase tracking-wide text-muted">Fraud score</p>
                      <p className="mt-1.5 font-mono text-lg font-semibold text-ink">
                        {formatPercent(explanation.fraud_probability, 2)}
                      </p>
                    </div>
                    <div className="rounded-lg border border-line bg-charcoal/40 p-3">
                      <p className="text-[10px] font-medium uppercase tracking-wide text-muted">Prediction</p>
                      <div className="mt-2">
                        <PredictionBadge prediction={explanation.prediction} />
                      </div>
                    </div>
                    <div className="rounded-lg border border-line bg-charcoal/40 p-3">
                      <p className="text-[10px] font-medium uppercase tracking-wide text-muted">Base log-odds</p>
                      <p className="mt-1.5 font-mono text-lg font-semibold text-ink">
                        {formatScore(explanation.base_value_log_odds, 3)}
                      </p>
                    </div>
                  </div>

                  <div className="mt-5">
                    <ContributionChart contributions={topLocal} />
                  </div>

                  <div className="mt-3 flex flex-wrap items-center gap-4 text-[11px] text-muted">
                    <span className="inline-flex items-center gap-1.5">
                      <span className="h-2 w-2 rounded-sm bg-amber" /> Increases risk
                    </span>
                    <span className="inline-flex items-center gap-1.5">
                      <span className="h-2 w-2 rounded-sm bg-signal" /> Decreases risk
                    </span>
                    <span className="ml-auto font-mono">Top 10 of {explanation.contributions.length}</span>
                  </div>

                  <details className="mt-4 rounded-lg border border-line/80 bg-charcoal/40">
                    <summary className="cursor-pointer select-none px-4 py-3 text-xs font-medium text-slate-300 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent-bright">
                      View all {explanation.contributions.length} feature contributions
                    </summary>
                    <div className="max-h-72 overflow-auto border-t border-line/70">
                      <table className="w-full text-left text-xs">
                        <thead className="sticky top-0 bg-panel-raised text-[10px] uppercase tracking-[0.1em] text-muted">
                          <tr>
                            <th className="px-4 py-2.5 font-medium">Feature</th>
                            <th className="px-4 py-2.5 text-right font-medium">SHAP log-odds</th>
                            <th className="px-4 py-2.5 font-medium">Effect</th>
                          </tr>
                        </thead>
                        <tbody>
                          {explanation.contributions.map((item) => (
                            <tr key={item.feature} className="border-t border-line/40">
                              <td className="px-4 py-2.5 text-slate-300">
                                {featureLabel(item.feature)}
                                {featureLabel(item.feature) !== item.feature && (
                                  <span className="ml-2 font-mono text-[10px] text-slate-500">
                                    {item.feature}
                                  </span>
                                )}
                              </td>
                              <td className="px-4 py-2.5 text-right font-mono text-slate-200">
                                {item.contribution >= 0 ? "+" : ""}
                                {formatScore(item.contribution, 4)}
                              </td>
                              <td
                                className={`px-4 py-2.5 ${
                                  item.contribution >= 0 ? "text-amber-300" : "text-signal-bright"
                                }`}
                              >
                                {item.contribution >= 0 ? "Increases risk" : "Decreases risk"}
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </details>

                  <dl className="mt-4 grid gap-2 border-t border-line/70 pt-4 text-xs sm:grid-cols-2">
                    <div className="flex items-center gap-2 text-muted">
                      <ShieldQuestion className="h-3.5 w-3.5" aria-hidden="true" />
                      <dt>Model version</dt>
                      <dd className="ml-auto font-mono text-slate-200">v{explanation.model_version}</dd>
                    </div>
                    <div className="flex items-center gap-2 text-muted">
                      <Info className="h-3.5 w-3.5" aria-hidden="true" />
                      <dt>Scored</dt>
                      <dd className="ml-auto text-slate-200">{formatDateTime(explanation.created_at)}</dd>
                    </div>
                  </dl>

                  <div className="mt-4">
                    <InfoNote>{explanation.caveat}</InfoNote>
                  </div>
                </>
              )}
            </Card>
          )}
        </div>
      </div>
    </>
  );
}