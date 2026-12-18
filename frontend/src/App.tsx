import { lazy, Suspense } from "react";
import type { ReactNode } from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import Layout from "./components/Layout";
import { Spinner } from "./components/ui";

const OverviewPage = lazy(() => import("./pages/OverviewPage"));
const AnalyzePage = lazy(() => import("./pages/AnalyzePage"));
const HistoryPage = lazy(() => import("./pages/HistoryPage"));
const PerformancePage = lazy(() => import("./pages/PerformancePage"));
const ExplainabilityPage = lazy(() => import("./pages/ExplainabilityPage"));

function Page({ children }: { children: ReactNode }) {
  return <Suspense fallback={<Spinner label="Loading workspace page" />}>{children}</Suspense>;
}

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<Page><OverviewPage /></Page>} />
        <Route path="analyze" element={<Page><AnalyzePage /></Page>} />
        <Route path="history" element={<Page><HistoryPage /></Page>} />
        <Route path="performance" element={<Page><PerformancePage /></Page>} />
        <Route path="explainability" element={<Page><ExplainabilityPage /></Page>} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  );
}