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
const FarmerPage = lazy(() =>
  import('./pages/FarmerPage').then((module) => ({ default: module.FarmerPage }))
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

  return (
    <Suspense fallback={<PageLoading />}>
      <Routes>
        <Route path="/" element={<FarmerPage />} />
        <Route
          path="/officer"
          element={isAuthenticated ? <Navigate to="/officer/dashboard" replace /> : <OfficerLoginPage />}
        />
        <Route
          path="/officer/*"
          element={
            isAuthenticated ? (
              <AppShell>
                <Routes>
                  <Route path="dashboard" element={<OfficerDashboardPage />} />
                  <Route path="map" element={<OutbreakMapPage />} />
                  <Route path="alerts-risk" element={<AlertsRiskPage />} />
                  <Route path="*" element={<Navigate to="dashboard" replace />} />
                </Routes>
              </AppShell>
            ) : (
              <Navigate to="/officer" replace />
            )
          }
        />
        <Route path="/dashboard" element={<Navigate to="/officer/dashboard" replace />} />
        <Route path="/map" element={<Navigate to="/officer/map" replace />} />
        <Route path="/alerts-risk" element={<Navigate to="/officer/alerts-risk" replace />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </Suspense>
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
