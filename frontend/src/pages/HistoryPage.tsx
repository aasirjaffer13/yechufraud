import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ChevronLeft, ChevronRight, Search, X } from "lucide-react";
import { ApiError, getTransactions } from "../api";
import type { PredictionList } from "../types";
import { compactId, formatDateTime, formatPercent } from "../utils/format";
import {
  Card,
  EmptyState,
  ErrorState,
  PageHeader,
  PredictionBadge,
  RiskBadge,
  Spinner,
} from "../components/ui";

const PAGE_SIZE = 15;

export default function HistoryPage() {
  const [data, setData] = useState<PredictionList | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [debouncedSearch, setDebouncedSearch] = useState("");
  const [risk, setRisk] = useState("");
  const [prediction, setPrediction] = useState("");
  const [offset, setOffset] = useState(0);

  useEffect(() => {
    const timeout = window.setTimeout(() => {
      setDebouncedSearch(search.trim());
      setOffset(0);
    }, 300);
    return () => window.clearTimeout(timeout);
  }, [search]);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setData(
        await getTransactions({
          limit: PAGE_SIZE,
          offset,
          riskCategory: risk || null,
          prediction: prediction === "" ? null : prediction === "true",
          search: debouncedSearch || null,
        }),
      );
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : "Unable to load prediction history.");
    } finally {
      setLoading(false);
    }
  }, [debouncedSearch, offset, prediction, risk]);

  useEffect(() => {
    void load();
  }, [load]);

  const total = data?.total ?? 0;
  const start = total === 0 ? 0 : offset + 1;
  const end = Math.min(offset + PAGE_SIZE, total);
  const filtersActive = Boolean(search.trim() || risk || prediction);

  function clearFilters() {
    setSearch("");
    setDebouncedSearch("");
    setRisk("");
    setPrediction("");
    setOffset(0);
  }

  return (
    <>
      <PageHeader
        title="Prediction history"
        description="Browse stored prediction outcomes. Search by transaction ID, risk category, or model version, and narrow results with the filters."
      />

      <div className="mb-5 grid gap-3 md:grid-cols-12">
        <div className="relative md:col-span-4">
          <Search
            className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-500"
            aria-hidden="true"
          />
          <label htmlFor="history-search" className="sr-only">
            Search prediction history
          </label>
          <input
            id="history-search"
            className="field pl-9"
            type="search"
            placeholder="Search ID, risk, or model version"
            value={search}
            onChange={(event) => setSearch(event.target.value)}
          />
        </div>
        <div className="md:col-span-3">
          <label htmlFor="history-risk" className="sr-only">
            Risk band
          </label>
          <select
            id="history-risk"
            className="field font-sans"
            value={risk}
            onChange={(event) => {
              setRisk(event.target.value);
              setOffset(0);
            }}
          >
            <option value="">All risk bands</option>
            <option value="low">Low risk</option>
            <option value="medium">Medium risk</option>
            <option value="high">High risk</option>
          </select>
        </div>
        <div className="md:col-span-3">
          <label htmlFor="history-prediction" className="sr-only">
            Prediction
          </label>
          <select
            id="history-prediction"
            className="field font-sans"
            value={prediction}
            onChange={(event) => {
              setPrediction(event.target.value);
              setOffset(0);
            }}
          >
            <option value="">All predictions</option>
            <option value="true">Potential fraud</option>
            <option value="false">Legitimate</option>
          </select>
        </div>
        <div className="md:col-span-2">
          <button
            type="button"
            onClick={clearFilters}
            disabled={!filtersActive}
            className="button-secondary w-full"
          >
            <X className="h-3.5 w-3.5" aria-hidden="true" />
            Clear filters
          </button>
        </div>
      </div>

      {error && (
        <div className="mb-5">
          <ErrorState message={error} onRetry={() => void load()} />
        </div>
      )}

      <Card className="p-0 sm:p-0" title="" >
        {loading && !data ? (
          <Spinner label="Loading stored predictions" />
        ) : !data || data.items.length === 0 ? (
          <div className="p-5">
            <EmptyState
              title={debouncedSearch || risk || prediction ? "No predictions match these filters" : "No prediction history yet"}
              description={
                debouncedSearch || risk || prediction
                  ? "Try clearing search or choosing a broader filter."
                  : "Scored transactions will be stored here with their model version and risk band."
              }
              action={
                <Link to="/analyze" className="button-primary">
                  Analyze a transaction
                </Link>
              }
            />
          </div>
        ) : (
          <>
            <div className="table-shell rounded-b-none border-0 border-b border-line/50">
              <table className="table-base">
                <thead>
                  <tr>
                    <th>Transaction ID</th>
                    <th>Transaction timestamp</th>
                    <th>Prediction</th>
                    <th>Risk score</th>
                    <th>Risk band</th>
                    <th>Model version</th>
                    <th>Created</th>
                    <th><span className="sr-only">Explanation</span></th>
                  </tr>
                </thead>
                <tbody>
                  {data.items.map((item) => (
                    <tr key={item.id}>
                      <td className="font-mono text-xs font-medium text-ink">{compactId(item.id)}</td>
                      <td>{formatDateTime(item.transaction_timestamp)}</td>
                      <td><PredictionBadge prediction={item.prediction} /></td>
                      <td className="font-mono">{formatPercent(item.fraud_probability, 2)}</td>
                      <td><RiskBadge category={item.risk_category} /></td>
                      <td className="font-mono text-xs text-muted">v{item.model_version}</td>
                      <td className="text-xs text-muted">{formatDateTime(item.created_at)}</td>
                      <td className="text-right">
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
            <div className="flex flex-col items-start justify-between gap-3 px-5 py-4 sm:flex-row sm:items-center">
              <p className="text-xs text-muted" aria-live="polite">
                Showing <span className="font-mono text-slate-300">{start}–{end}</span> of{" "}
                <span className="font-mono text-slate-300">{total}</span> stored predictions
                {loading && <span className="ml-2 text-slate-500">updating…</span>}
              </p>
              <div className="flex gap-2">
                <button
                  type="button"
                  className="button-secondary px-3 py-2 text-xs"
                  onClick={() => setOffset(Math.max(0, offset - PAGE_SIZE))}
                  disabled={offset === 0 || loading}
                >
                  <ChevronLeft className="h-3.5 w-3.5" aria-hidden="true" />
                  Previous
                </button>
                <button
                  type="button"
                  className="button-secondary px-3 py-2 text-xs"
                  onClick={() => setOffset(offset + PAGE_SIZE)}
                  disabled={offset + PAGE_SIZE >= total || loading}
                >
                  Next
                  <ChevronRight className="h-3.5 w-3.5" aria-hidden="true" />
                </button>
              </div>
            </div>
          </>
        )}
      </Card>
    </>
  );
}