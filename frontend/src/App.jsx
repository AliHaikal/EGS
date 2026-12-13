import React from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import ProtectedRoute from "./auth/ProtectedRoute";
import Navbar from "./components/Navbar";
import { AuthProvider } from "./context/AuthContext";
import AdminDashboardPage from "./pages/admin/AdminDashboardPage";
import OrganizerDashboardPage from "./pages/organizer/OrganizerDashboardPage";
import PlayerDashboardPage from "./pages/player/PlayerDashboardPage";
import ForgotPasswordPage from "./pages/viewer/ForgotPasswordPage";
import HomePage from "./pages/viewer/HomePage";
import LoginPage from "./pages/viewer/LoginPage";
import RegisterPage from "./pages/viewer/RegisterPage";

export default function App() {
  return (
    <AuthProvider>
      <div className="app-shell">
        <Navbar />
        <main className="main-container">
          <Routes>
            <Route path="/" element={<HomePage />} />
            <Route path="/login" element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />
            <Route path="/forgot-password" element={<ForgotPasswordPage />} />

            <Route
              path="/admin/dashboard"
              element={
                <ProtectedRoute allowedRoles={["ADMIN"]}>
                  <AdminDashboardPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/organizer/dashboard"
              element={
                <ProtectedRoute allowedRoles={["ORGANIZER", "ADMIN"]}>
                  <OrganizerDashboardPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/player/dashboard"
              element={
                <ProtectedRoute allowedRoles={["PLAYER", "ADMIN"]}>
                  <PlayerDashboardPage />
                </ProtectedRoute>
              }
            />

            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </main>
      </div>
    </AuthProvider>
  );
}
