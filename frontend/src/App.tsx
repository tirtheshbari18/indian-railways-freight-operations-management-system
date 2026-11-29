import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider, useAuth } from "./lib/auth";
import { ThemeProvider } from "./lib/theme";
import { Layout } from "./components/Layout";
import { LoadingState } from "./components/StateViews";
import { LoginPage } from "./pages/LoginPage";
import { DashboardPage } from "./pages/DashboardPage";
import { ConsignmentsPage } from "./pages/ConsignmentsPage";
import { ConsignmentDetailPage } from "./pages/ConsignmentDetailPage";
import { WagonsRakesPage } from "./pages/WagonsRakesPage";
import { TerminalsPage } from "./pages/TerminalsPage";
import { AnalyticsPage } from "./pages/AnalyticsPage";
import { ImportsReportsPage } from "./pages/ImportsReportsPage";
import { AuditLogsPage } from "./pages/AuditLogsPage";
import { AdminUsersPage } from "./pages/AdminUsersPage";
import { LocomotivesPage } from "./pages/LocomotivesPage";
import { WagonMasterPage } from "./pages/WagonMasterPage";
import { RakeFormationBuilderPage } from "./pages/RakeFormationBuilderPage";
import { DfcNetworkPage } from "./pages/DfcNetworkPage";
import { LiveDispatcherPage } from "./pages/LiveDispatcherPage";

function AppRoutes() {
  const { user, loading } = useAuth();

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-50 dark:bg-slate-950">
        <LoadingState message="Verifying session..." />
      </div>
    );
  }

  if (!user) {
    return (
      <Routes>
        <Route path="*" element={<LoginPage />} />
      </Routes>
    );
  }

  return (
    <Routes>
      <Route element={<Layout />}>
        <Route path="/" element={<DashboardPage />} />
        <Route path="/locomotives" element={<LocomotivesPage />} />
        <Route path="/wagons-master" element={<WagonMasterPage />} />
        <Route path="/rake-builder" element={<RakeFormationBuilderPage />} />
        <Route path="/dfc-network" element={<DfcNetworkPage />} />
        <Route path="/tracking" element={<LiveDispatcherPage />} />
        <Route path="/scheduling" element={<LiveDispatcherPage schedulingView />} />
        <Route path="/consignments" element={<ConsignmentsPage />} />
        <Route path="/consignments/:id" element={<ConsignmentDetailPage />} />
        <Route path="/fleet" element={<WagonsRakesPage />} />
        <Route path="/terminals" element={<TerminalsPage />} />
        <Route path="/analytics" element={<AnalyticsPage />} />
        <Route path="/imports-reports" element={<ImportsReportsPage />} />
        <Route path="/audit-logs" element={<AuditLogsPage />} />
        <Route path="/admin/users" element={<AdminUsersPage />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  );
}

export default function App() {
  return (
    <ThemeProvider>
      <BrowserRouter>
        <AuthProvider>
          <AppRoutes />
        </AuthProvider>
      </BrowserRouter>
    </ThemeProvider>
  );
}
