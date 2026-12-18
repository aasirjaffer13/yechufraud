import type { ReactNode } from "react";
import { AlertTriangle, Inbox, LoaderCircle, RefreshCw } from "lucide-react";
import type { RiskCategory } from "../types";
import { cn, riskLabels, riskStyles } from "../utils/format";

export function Card({
  children,
  className,
  title,
  eyebrow,
  action,
}: {
  children: ReactNode;
  className?: string;
  title?: string;
  eyebrow?: string;
  action?: ReactNode;
}) {
  return (
    <section className={cn("panel p-5 sm:p-6", className)}>
      {(title || action) && (
        <div className="mb-5 flex items-start justify-between gap-4">
          <div>
            {eyebrow && (
              <p className="mb-1 text-[11px] font-semibold uppercase tracking-[0.16em] text-muted">
                {eyebrow}
              </p>
            )}
            {title && <h2 className="text-base font-semibold text-ink">{title}</h2>}
          </div>
          {action}
        </div>
      )}
      {children}
    </section>
  );
}

export function PageHeader({
  title,
  description,
  children,
}: {
  title: string;
  description: string;
  children?: ReactNode;
}) {
  return (
    <header className="mb-7 flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
      <div>
        <p className="mb-2 text-[11px] font-semibold uppercase tracking-[0.2em] text-accent-bright">
          YechuFraud workspace
        </p>
        <h1 className="text-2xl font-semibold tracking-tight text-ink sm:text-[28px]">{title}</h1>
        <p className="mt-2 max-w-2xl text-sm leading-6 text-muted">{description}</p>
      </div>
      {children && <div className="flex shrink-0 items-center gap-2">{children}</div>}
    </header>
  );
}

export function RiskBadge({ category }: { category: RiskCategory }) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[11px] font-semibold uppercase tracking-wide",
        riskStyles[category],
      )}
    >
      <span className="h-1.5 w-1.5 rounded-full bg-current" />
      {riskLabels[category]}
    </span>
  );
}

export function PredictionBadge({ prediction }: { prediction: boolean }) {
  return (
    <span
      className={cn(
        "inline-flex rounded-md px-2 py-1 text-[11px] font-semibold uppercase tracking-wide",
        prediction ? "bg-danger-soft text-red-300" : "bg-signal-soft text-signal-bright",
      )}
    >
      {prediction ? "Potential fraud" : "Legitimate"}
    </span>
  );
}

export function MetricCard({
  label,
  value,
  detail,
  icon,
  accent = "accent",
}: {
  label: string;
  value: string;
  detail: string;
  icon?: ReactNode;
  accent?: "accent" | "signal" | "amber" | "danger" | "neutral";
}) {
  const accents = {
    accent: "text-accent-bright bg-accent-soft",
    signal: "text-signal-bright bg-signal-soft",
    amber: "text-amber-300 bg-amber-soft",
    danger: "text-red-300 bg-danger-soft",
    neutral: "text-slate-300 bg-panel-raised",
  };
  return (
    <div className="panel relative overflow-hidden p-5">
      <div className="flex items-start justify-between gap-4">
        <p className="text-xs font-medium uppercase tracking-[0.12em] text-muted">{label}</p>
        {icon && (
          <span className={cn("rounded-lg p-2", accents[accent])} aria-hidden="true">
            {icon}
          </span>
        )}
      </div>
      <p className="mt-4 font-mono text-[28px] font-semibold leading-none tracking-tight text-ink">
        {value}
      </p>
      <p className="mt-3 text-xs leading-5 text-muted">{detail}</p>
    </div>
  );
}

export function Spinner({ label = "Loading" }: { label?: string }) {
  return (
    <div className="flex min-h-40 items-center justify-center gap-3 text-sm text-muted" role="status">
      <LoaderCircle className="h-4 w-4 animate-spin text-accent-bright" aria-hidden="true" />
      {label}
    </div>
  );
}

export function ErrorState({
  message,
  onRetry,
}: {
  message: string;
  onRetry?: () => void;
}) {
  return (
    <div
      className="flex flex-col items-start gap-4 rounded-xl border border-danger/30 bg-danger-soft/60 p-5 sm:flex-row sm:items-center sm:justify-between"
      role="alert"
    >
      <div className="flex items-start gap-3">
        <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-red-300" aria-hidden="true" />
        <div>
          <p className="text-sm font-semibold text-red-200">Backend request failed</p>
          <p className="mt-1 text-sm leading-6 text-red-100/75">{message}</p>
        </div>
      </div>
      {onRetry && (
        <button type="button" onClick={onRetry} className="button-secondary shrink-0">
          <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
          Retry
        </button>
      )}
    </div>
  );
}

export function EmptyState({
  title,
  description,
  action,
}: {
  title: string;
  description: string;
  action?: ReactNode;
}) {
  return (
    <div className="flex min-h-44 flex-col items-center justify-center rounded-xl border border-dashed border-line bg-charcoal/40 px-6 py-10 text-center">
      <span className="mb-3 rounded-full border border-line bg-panel p-3 text-muted" aria-hidden="true">
        <Inbox className="h-5 w-5" />
      </span>
      <h3 className="text-sm font-semibold text-ink">{title}</h3>
      <p className="mt-2 max-w-md text-sm leading-6 text-muted">{description}</p>
      {action && <div className="mt-4">{action}</div>}
    </div>
  );
}

export function InfoNote({ children }: { children: ReactNode }) {
  return (
    <p className="rounded-lg border border-line/80 bg-charcoal/50 px-4 py-3 text-xs leading-5 text-muted">
      {children}
    </p>
  );
}