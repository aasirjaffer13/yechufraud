import { useEffect, useState } from "react";
import { NavLink, Outlet } from "react-router-dom";
import {
  Activity,
  BrainCircuit,
  Gauge,
  History,
  LayoutDashboard,
  ShieldCheck,
} from "lucide-react";
import type { LucideIcon } from "lucide-react";
import { getHealth } from "../api";
import type { Health } from "../types";
import { cn } from "../utils/format";

const navigation: Array<{ to: string; label: string; icon: LucideIcon; end?: boolean }> = [
  { to: "/", label: "Overview", icon: LayoutDashboard, end: true },
  { to: "/analyze", label: "Transaction analysis", icon: Activity },
  { to: "/history", label: "History", icon: History },
  { to: "/performance", label: "Model performance", icon: Gauge },
  { to: "/explainability", label: "Explainability", icon: BrainCircuit },
];

function Navigation({ onNavigate }: { onNavigate?: () => void }) {
  return (
    <nav className="space-y-1" aria-label="Primary navigation">
      {navigation.map(({ to, label, icon: Icon, end }) => (
        <NavLink
          key={to}
          to={to}
          end={end}
          onClick={onNavigate}
          className={({ isActive }) =>
            cn(
              "group flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors",
              isActive
                ? "bg-accent-soft text-accent-bright"
                : "text-slate-400 hover:bg-panel-raised hover:text-ink",
            )
          }
        >
          <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
          {label}
        </NavLink>
      ))}
    </nav>
  );
}

function Brand() {
  return (
    <div className="flex items-center gap-3">
      <div className="flex h-9 w-9 items-center justify-center rounded-lg border border-accent/25 bg-accent-soft text-accent-bright">
        <ShieldCheck className="h-5 w-5" aria-hidden="true" />
      </div>
      <div>
        <p className="text-sm font-semibold tracking-tight text-ink">YechuFraud</p>
        <p className="text-[10px] font-medium uppercase tracking-[0.16em] text-muted">
          Fraud intelligence
        </p>
      </div>
    </div>
  );
}

export default function Layout() {
  const [health, setHealth] = useState<Health | null>(null);
  const [healthError, setHealthError] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);

  useEffect(() => {
    let cancelled = false;
    getHealth()
      .then((data) => {
        if (!cancelled) setHealth(data);
      })
      .catch(() => {
        if (!cancelled) setHealthError(true);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const statusLabel = healthError
    ? "API offline"
    : health?.status === "healthy"
      ? "System operational"
      : health?.status === "degraded"
        ? "Model unavailable"
        : health
          ? "Service unhealthy"
          : "Checking status";
  const statusColor =
    healthError || health?.status === "unhealthy"
      ? "bg-danger"
      : health?.status === "healthy"
        ? "bg-signal"
        : "bg-amber";

  return (
    <div className="min-h-screen bg-charcoal text-ink">
      <aside className="fixed inset-y-0 left-0 z-30 hidden w-64 flex-col border-r border-line/70 bg-navy px-4 py-5 lg:flex">
        <div className="px-2">
          <Brand />
        </div>
        <div className="mt-8 flex-1">
          <p className="mb-3 px-3 text-[10px] font-semibold uppercase tracking-[0.18em] text-slate-500">
            Workspace
          </p>
          <Navigation />
        </div>
        <div className="rounded-xl border border-line/80 bg-panel/70 p-4">
          <div className="flex items-center gap-2 text-xs font-medium text-slate-300">
            <span className={cn("h-1.5 w-1.5 rounded-full", statusColor)} />
            {statusLabel}
          </div>
          <p className="mt-2 font-mono text-[11px] text-muted">
            Model {health?.model_version ?? "—"}
          </p>
          <p className="mt-3 border-t border-line/70 pt-3 text-[11px] leading-5 text-slate-500">
            Decision-support prototype. Scores are uncalibrated model outputs.
          </p>
        </div>
      </aside>

      <div className="lg:pl-64">
        <header className="sticky top-0 z-20 flex items-center justify-between border-b border-line/70 bg-charcoal/95 px-4 py-3 backdrop-blur lg:hidden">
          <Brand />
          <button
            type="button"
            className="button-secondary px-3 py-2"
            onClick={() => setMobileOpen((open) => !open)}
            aria-expanded={mobileOpen}
            aria-controls="mobile-navigation"
          >
            Menu
          </button>
        </header>
        {mobileOpen && (
          <div
            id="mobile-navigation"
            className="border-b border-line/70 bg-navy px-4 py-4 lg:hidden"
          >
            <Navigation onNavigate={() => setMobileOpen(false)} />
          </div>
        )}

        <main className="mx-auto w-full max-w-[1500px] px-4 py-7 sm:px-6 lg:px-8 lg:py-9">
          <Outlet />
        </main>
        <footer className="mx-auto flex w-full max-w-[1500px] flex-col justify-between gap-2 px-4 pb-7 text-[11px] leading-5 text-slate-500 sm:flex-row sm:px-6 lg:px-8">
          <span>YechuFraud ? Explainable Financial Fraud Detection</span>
          <span>Prototype only — not a production banking authorization system.</span>
        </footer>
      </div>
    </div>
  );
}