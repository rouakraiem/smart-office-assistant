import { Navigate, Route, Routes } from "react-router-dom";
import Layout from "./components/Layout";
import About from "./pages/About";
import ActivityAnalysis from "./pages/ActivityAnalysis";
import Dashboard from "./pages/Dashboard";
import History from "./pages/History";
import LiveMonitoring from "./pages/LiveMonitoring";
import Recommendations from "./pages/Recommendations";
import SessionDetailPage from "./pages/SessionDetail";
import SettingsPage from "./pages/Settings";

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<Dashboard />} />
        <Route path="live" element={<LiveMonitoring />} />
        <Route path="activity" element={<ActivityAnalysis />} />
        <Route path="recommendations" element={<Recommendations />} />
        <Route path="history" element={<History />} />
        <Route path="history/:id" element={<SessionDetailPage />} />
        <Route path="settings" element={<SettingsPage />} />
        <Route path="about" element={<About />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  );
}
