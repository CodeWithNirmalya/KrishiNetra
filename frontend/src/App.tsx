import React, { Suspense, lazy } from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AuthProvider, useAuth } from './context/AuthContext';
import { AppShell } from './components/layout/AppShell';

const OfficerLoginPage = lazy(() =>
  import('./pages/OfficerLoginPage').then((module) => ({ default: module.OfficerLoginPage }))
);
const OfficerDashboardPage = lazy(() =>
  import('./pages/OfficerDashboardPage').then((module) => ({ default: module.OfficerDashboardPage }))
);
const OutbreakMapPage = lazy(() =>
  import('./pages/OutbreakMapPage').then((module) => ({ default: module.OutbreakMapPage }))
);
const AlertsRiskPage = lazy(() =>
  import('./pages/AlertsRiskPage').then((module) => ({ default: module.AlertsRiskPage }))
);

const PageLoading: React.FC = () => (
  <div className="flex min-h-48 items-center justify-center text-sm text-emerald-200/70" role="status">
    Loading page...
  </div>
);

class ErrorBoundary extends React.Component<
  { children: React.ReactNode },
  { error: Error | null }
> {
  constructor(props: { children: React.ReactNode }) {
    super(props);
    this.state = { error: null };
  }
  static getDerivedStateFromError(error: Error) {
    return { error };
  }
  render() {
    if (this.state.error) {
      return (
        <div className="min-h-screen bg-[#04120D] text-emerald-100 flex items-center justify-center p-6">
          <div className="max-w-lg rounded-2xl border border-rose-400/40 bg-rose-950/40 p-6 space-y-2">
            <h1 className="font-bold text-lg text-rose-200">KrishiNetra UI Error</h1>
            <pre className="text-xs text-rose-100/80 whitespace-pre-wrap">
              {this.state.error.message}
            </pre>
          </div>
        </div>
      );
    }
    return this.props.children;
  }
}

const AppRoutes: React.FC = () => {
  const { isAuthenticated } = useAuth();

  if (!isAuthenticated) {
    return (
      <Suspense fallback={<PageLoading />}>
        <OfficerLoginPage />
      </Suspense>
    );
  }

  return (
    <AppShell>
      <Suspense fallback={<PageLoading />}>
        <Routes>
          <Route path="/dashboard" element={<OfficerDashboardPage />} />
          <Route path="/map" element={<OutbreakMapPage />} />
          <Route path="/alerts-risk" element={<AlertsRiskPage />} />
          <Route path="*" element={<Navigate to="/dashboard" replace />} />
        </Routes>
      </Suspense>
    </AppShell>
  );
};

export function App() {
  return (
    <ErrorBoundary>
      <AuthProvider>
        <BrowserRouter>
          <AppRoutes />
        </BrowserRouter>
      </AuthProvider>
    </ErrorBoundary>
  );
}

export default App;
