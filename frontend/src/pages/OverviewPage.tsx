import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight,
  CircleDollarSign,
  Percent,
  RefreshCw,
  ScanSearch,
  ShieldAlert,
  ShieldCheck,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { ApiError, getAnalyticsSummary } from "../api";
import type { AnalyticsSummary } from "../types";
import {
  compactId,
  formatDateTime,
  formatNumber,
  formatPercent,
  riskBarColors,
  riskLabels,
} from "../utils/format";
import {
  Card,
  EmptyState,
  ErrorState,
  MetricCard,
  PageHeader,
  PredictionBadge,
  RiskBadge,
  Spinner,
} from "../components/ui";

const tooltipStyle = {
  backgroundColor: "#0D1722",
  border: "1px solid #22364C",
  borderRadius: "8px",
  color: "#E8EFF7",
  fontSize: "12px",
};

export default function OverviewPage() {
  const [summary, setSummary] = useState<AnalyticsSummary | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setSummary(await getAnalyticsSummary());
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : "Unable to load analytics summary.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  if (loading && !summary) {
    return (
      <>
        <PageHeader
          title="Fraud overview"
          description="Operational snapshot of scored transactions, risk distribution, and recent model activity."
        />
        <Spinner label="Loading prediction analytics" />
      </>
    );
  }

  if (error && !summary) {
    return (
      <>
        <PageHeader
          title="Fraud overview"
          description="Operational snapshot of scored transactions, risk distribution, and recent model activity."
        />
        <ErrorState message={error} onRetry={() => void load()} />
      </>
    );
  }

  if (!summary) return null;

  const fraudShare =
    summary.total_transactions > 0
      ? summary.potential_fraud_count / summary.total_transactions
      : 0;
  const riskData = summary.risk_distribution.map((item) => ({
    ...item,
    label: riskLabels[item.category],
  }));
  const hasActivity = summary.activity.length > 1;

  return (
    <>
      <PageHeader
        title="Fraud overview"
        description="Operational snapshot of scored transactions, risk distribution, and recent model activity."
      >
        <button type="button" onClick={() => void load()} className="button-secondary" disabled={loading}>
          <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} aria-hidden="true" />
          Refresh
        </button>
      </PageHeader>

      {error && (
        <div className="mb-5">
          <ErrorState message={error} onRetry={() => void load()} />
        </div>
      )}

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <MetricCard
          label="Transactions analyzed"
          value={formatNumber(summary.total_transactions)}
          detail="Stored prediction records from this environment."
          icon={<ScanSearch className="h-4 w-4" />}
          accent="neutral"
        />
        <MetricCard
          label="Potential fraud detections"
          value={formatNumber(summary.potential_fraud_count)}
          detail={`${formatPercent(fraudShare, 2)} of scored transactions exceed the alert threshold.`}
          icon={<ShieldAlert className="h-4 w-4" />}
          accent="danger"
        />
        <MetricCard
          label="Legitimate predictions"
          value={formatNumber(summary.legitimate_count)}
          detail="Transactions not flagged by the active model threshold."
          icon={<ShieldCheck className="h-4 w-4" />}
          accent="signal"
        />
        <MetricCard
          label="Average fraud score"
          value={formatPercent(summary.average_fraud_probability, 2)}
          detail="Mean uncalibrated model score across stored predictions."
          icon={<Percent className="h-4 w-4" />}
          accent="amber"
        />
      </div>

      <div className="mt-5 grid gap-5 xl:grid-cols-5">
        <Card
          title="Prediction distribution by risk band"
          eyebrow="Risk configuration"
          className="xl:col-span-2"
        >
          {summary.total_transactions === 0 ? (
            <EmptyState
              title="No risk distribution yet"
              description="Risk-band counts appear after a transaction is scored."
            />
          ) : (
            <div className="h-[260px]">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={riskData} margin={{ top: 12, right: 8, left: -22, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#22364C" vertical={false} />
                  <XAxis dataKey="label" tick={{ fill: "#8CA1B7", fontSize: 12 }} tickLine={false} axisLine={false} />
                  <YAxis allowDecimals={false} tick={{ fill: "#8CA1B7", fontSize: 12 }} tickLine={false} axisLine={false} />
                  <Tooltip contentStyle={tooltipStyle} cursor={{ fill: "rgba(36,53,72,0.35)" }} />
                  <Bar dataKey="count" name="Predictions" radius={[4, 4, 0, 0]}>
                    {riskData.map((entry) => (
                      <Cell key={entry.category} fill={riskBarColors[entry.category]} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </Card>

        <Card title="Scoring activity" eyebrow="Stored history" className="xl:col-span-3">
          {!hasActivity ? (
            <EmptyState
              title="Not enough activity to plot a trend"
              description="Score transactions on more than one date and the daily activity trend will appear here."
            />
          ) : (
            <div className="h-[260px]">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={summary.activity} margin={{ top: 12, right: 12, left: -18, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#22364C" vertical={false} />
                  <XAxis dataKey="date" tick={{ fill: "#8CA1B7", fontSize: 11 }} tickLine={false} axisLine={false} />
                  <YAxis allowDecimals={false} tick={{ fill: "#8CA1B7", fontSize: 12 }} tickLine={false} axisLine={false} />
                  <Tooltip contentStyle={tooltipStyle} />
                  <Line
                    type="monotone"
                    dataKey="total"
                    name="Transactions scored"
                    stroke="#3B82F6"
                    strokeWidth={2}
                    dot={{ r: 3, fill: "#3B82F6" }}
                    activeDot={{ r: 5 }}
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>
          )}
        </Card>
      </div>

      <Card
        title="Recent predictions"
        eyebrow="Latest activity"
        className="mt-5"
        action={
          <Link to="/history" className="inline-flex items-center gap-1.5 text-xs font-medium text-accent-bright hover:text-white">
            View history <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
          </Link>
        }
      >
        {summary.recent_predictions.length === 0 ? (
          <EmptyState
            title="No transactions analyzed yet"
            description="Submit a transaction in Transaction analysis to create the first stored prediction and explanation."
            action={
              <Link to="/analyze" className="button-primary">
                <CircleDollarSign className="h-4 w-4" aria-hidden="true" />
                Analyze a transaction
              </Link>
            }
          />
        ) : (
          <div className="table-shell">
            <table className="table-base">
              <thead>
                <tr>
                  <th>Transaction</th>
                  <th>Event time</th>
                  <th>Prediction</th>
                  <th>Fraud score</th>
                  <th>Risk band</th>
                  <th>Model</th>
                  <th><span className="sr-only">Open</span></th>
                </tr>
              </thead>
              <tbody>
                {summary.recent_predictions.map((item) => (
                  <tr key={item.id}>
                    <td className="font-mono text-xs text-ink">{compactId(item.id)}</td>
                    <td>{formatDateTime(item.transaction_timestamp)}</td>
                    <td><PredictionBadge prediction={item.prediction} /></td>
                    <td className="font-mono">{formatPercent(item.fraud_probability, 2)}</td>
                    <td><RiskBadge category={item.risk_category} /></td>
                    <td className="font-mono text-xs text-muted">v{item.model_version}</td>
                    <td>
                      <Link
                        to={`/explainability?transaction=${item.id}`}
                        className="text-xs font-medium text-accent-bright hover:text-white"
                      >
                        Explain
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </>
  );
}