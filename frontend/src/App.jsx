import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { AuthProvider } from "./context/AuthContext";
import AppShell from "./components/layout/AppShell";
import Login from "./pages/Login";
import Register from "./pages/Register";
import Dashboard from "./pages/Dashboard";
import EmailIntelligence from "./pages/EmailIntelligence";
import DocumentProcessing from "./pages/DocumentProcessing";
import WorkflowAutomation from "./pages/WorkflowAutomation";
import TaskManagement from "./pages/TaskManagement";
import Analytics from "./pages/Analytics";
import ActivityLogs from "./pages/ActivityLogs";
import Settings from "./pages/Settings";

function ProtectedRoute({ children }) {
  const token = localStorage.getItem("autoflow_token");
  return token && token !== "demo_token" ? children : <Navigate to="/login" replace />;
}

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />
          <Route
            path="/"
            element={
              <ProtectedRoute>
                <AppShell />
              </ProtectedRoute>
            }
          >
            <Route index element={<Dashboard />} />
            <Route path="emails" element={<EmailIntelligence />} />
            <Route path="documents" element={<DocumentProcessing />} />
            <Route path="workflows" element={<WorkflowAutomation />} />
            <Route path="tasks" element={<TaskManagement />} />
            <Route path="analytics" element={<Analytics />} />
            <Route path="activity" element={<ActivityLogs />} />
            <Route path="settings" element={<Settings />} />
          </Route>
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}
