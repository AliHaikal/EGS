import React from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import ProtectedRoute from "./auth/ProtectedRoute";
import UiKitPage from "./pages/viewer/UiKitPage";
import Navbar from "./components/Navbar";
import GamesRail from "./components/GamesRail";
import SplashScreen from "./components/SplashScreen";
import Footer from "./components/Footer";
import PastEventsPage from "./pages/viewer/PastEventsPage";
import PastEventDetailPage from "./pages/viewer/PastEventDetailPage";
import PastEventPosterPage from "./pages/organizer/PastEventPosterPage";
import PastEventFormPage from "./pages/organizer/PastEventFormPage";
import SidebarLayout from "./components/SidebarLayout";
import { AuthProvider } from "./context/AuthContext";
import AdminDashboardPage from "./pages/admin/AdminDashboardPage";
import OrganizerDashboardPage from "./pages/organizer/OrganizerDashboardPage";
import PlayersPage from "./pages/organizer/PlayersPage";
import PlayerDashboardPage from "./pages/player/PlayerDashboardPage";
import TournamentFormPage from "./pages/organizer/TournamentFormPage";
import ForgotPasswordPage from "./pages/viewer/ForgotPasswordPage";
import HomePage from "./pages/viewer/HomePage";
import GamesPage from "./pages/viewer/GamesPage";
import GameDetailPage from "./pages/viewer/GameDetailPage";
import HelpPage from "./pages/viewer/HelpPage";
import OnboardingTour from "./components/OnboardingTour";
import LeaderboardPage from "./pages/viewer/LeaderboardPage";
import NotificationsPage from "./pages/viewer/NotificationsPage";
import LoginPage from "./pages/viewer/LoginPage";
import RegisterPage from "./pages/viewer/RegisterPage";
import TeamDetailPage from "./pages/viewer/TeamDetailPage";
import RouteTitles from "./components/PageMeta";
import BlogPage from "./pages/viewer/BlogPage";
import BlogPostPage from "./pages/viewer/BlogPostPage";
import CreditsPage from "./pages/viewer/CreditsPage";
import TeamsPage from "./pages/viewer/TeamsPage";
import TournamentDetailPage from "./pages/viewer/TournamentDetailPage";
import TournamentsPage from "./pages/viewer/TournamentsPage";

export default function App() {
  return (
    <AuthProvider>
      <div className="app-shell">
        <SplashScreen />
        <GamesRail />
        <Navbar />
        <OnboardingTour />
        <main className="main-container">
          <RouteTitles />
          <Routes>
            <Route path="/" element={<HomePage />} />
            <Route path="/login" element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />
            <Route path="/forgot-password" element={<ForgotPasswordPage />} />

            {/* Public read-only pages: viewers do not need to log in (UC-21) */}
            <Route path="/ui-kit" element={<UiKitPage />} />
            <Route path="/games" element={<GamesPage />} />
            <Route path="/games/:slug" element={<GameDetailPage />} />
            <Route path="/tournaments" element={<TournamentsPage />} />
            <Route path="/tournaments/:id" element={<TournamentDetailPage />} />
            <Route path="/help" element={<HelpPage />} />
            <Route path="/leaderboard" element={<LeaderboardPage />} />
            <Route path="/past-events" element={<PastEventsPage />} />
            <Route path="/past-events/from-poster" element={<ProtectedRoute allowedRoles={["ORGANIZER", "ADMIN"]}><PastEventPosterPage /></ProtectedRoute>} />
            <Route path="/past-events/new" element={<ProtectedRoute allowedRoles={["ORGANIZER", "ADMIN"]}><PastEventFormPage /></ProtectedRoute>} />
            <Route path="/past-events/:id" element={<PastEventDetailPage />} />
            <Route path="/past-events/:id/edit" element={<ProtectedRoute allowedRoles={["ORGANIZER", "ADMIN"]}><PastEventFormPage /></ProtectedRoute>} />
            <Route path="/blog" element={<BlogPage />} />
            <Route path="/blog/:slug" element={<BlogPostPage />} />
            <Route path="/credits" element={<CreditsPage />} />
            <Route path="/teams" element={<TeamsPage />} />
            <Route path="/teams/:id" element={<TeamDetailPage />} />

            <Route
              path="/organizer/tournaments/new"
              element={
                <ProtectedRoute allowedRoles={["ORGANIZER", "ADMIN"]}>
                  <TournamentFormPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/organizer/tournaments/:id/edit"
              element={
                <ProtectedRoute allowedRoles={["ORGANIZER", "ADMIN"]}>
                  <TournamentFormPage />
                </ProtectedRoute>
              }
            />

            <Route path="/players" element={<ProtectedRoute allowedRoles={["ORGANIZER", "ADMIN"]}><SidebarLayout><PlayersPage /></SidebarLayout></ProtectedRoute>} />
            <Route path="/notifications" element={<ProtectedRoute><SidebarLayout><NotificationsPage /></SidebarLayout></ProtectedRoute>} />

            <Route
              path="/admin/dashboard"
              element={
                <ProtectedRoute allowedRoles={["ADMIN"]}>
                  <SidebarLayout><AdminDashboardPage /></SidebarLayout>
                </ProtectedRoute>
              }
            />
            <Route
              path="/organizer/dashboard"
              element={
                <ProtectedRoute allowedRoles={["ORGANIZER", "ADMIN"]}>
                  <SidebarLayout><OrganizerDashboardPage /></SidebarLayout>
                </ProtectedRoute>
              }
            />
            <Route
              path="/player/dashboard"
              element={
                <ProtectedRoute allowedRoles={["PLAYER", "ADMIN"]}>
                  <SidebarLayout><PlayerDashboardPage /></SidebarLayout>
                </ProtectedRoute>
              }
            />

            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </main>
        <Footer />
      </div>
    </AuthProvider>
  );
}
