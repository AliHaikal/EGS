import React from "react";
import { Link, NavLink, useNavigate } from "react-router-dom";
import { LogOut, Shield, Trophy, User } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import NotificationBell from "./NotificationBell";

export default function Navbar() {
  const { user, isAuthenticated, logout, dashboardRoute } = useAuth();
  const navigate = useNavigate();

  const handleLogout = async () => {
    await logout();
    navigate("/login", { replace: true }); // SRS-35
  };

  return (
    <header className="navbar">
      <div className="navbar-inner">
        <Link to="/" className="brand">
          <span className="brand-badge">EGS</span>
          <span>Esport Gaming System</span>
        </Link>

        <nav className="nav-links" aria-label="Main navigation">
          <NavLink to="/" className="nav-link" end>
            <Trophy size={15} style={{ verticalAlign: "-2px", marginRight: 5 }} />
            Home
          </NavLink>

          <NavLink to="/tournaments" className="nav-link">Tournaments</NavLink>
          <NavLink to="/teams" className="nav-link">Teams</NavLink>
          <NavLink to="/leaderboard" className="nav-link">Leaderboard</NavLink>
          <NavLink to="/help" className="nav-link">Help</NavLink>

          {isAuthenticated ? (
            <>
              {user.role !== "VIEWER" && (
                <NavLink to={dashboardRoute} className="nav-link">
                  <Shield size={15} style={{ verticalAlign: "-2px", marginRight: 5 }} />
                  Dashboard
                </NavLink>
              )}
              {["ORGANIZER", "ADMIN"].includes(user.role) && <NavLink to="/players" className="nav-link">Players</NavLink>}
              <NotificationBell />
              <span className="nav-link muted">
                <User size={14} style={{ verticalAlign: "-2px", marginRight: 4 }} />
                {user.username} <span className="badge badge-role">{user.role}</span>
              </span>
              <button type="button" className="btn btn-secondary btn-sm" onClick={handleLogout}>
                <LogOut size={14} />
                Logout
              </button>
            </>
          ) : (
            <>
              <NavLink to="/login" className="nav-link">
                Login
              </NavLink>
              <NavLink to="/register" className="btn btn-primary btn-sm">
                Register
              </NavLink>
            </>
          )}
        </nav>
      </div>
    </header>
  );
}
