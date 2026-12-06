import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AuthProvider, useAuth } from './context/AuthContext';
import { AppShell } from './components/layout/AppShell';
import { OfficerLoginPage } from './pages/OfficerLoginPage';
import { OfficerDashboardPage } from './pages/OfficerDashboardPage';
import { OutbreakMapPage } from './pages/OutbreakMapPage';
import { AlertsRiskPage } from './pages/AlertsRiskPage';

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
    return <OfficerLoginPage />;
  }

  return (
    <AppShell>
      <Routes>
        <Route path="/dashboard" element={<OfficerDashboardPage />} />
        <Route path="/map" element={<OutbreakMapPage />} />
        <Route path="/alerts-risk" element={<AlertsRiskPage />} />
        <Route path="*" element={<Navigate to="/dashboard" replace />} />
      </Routes>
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
