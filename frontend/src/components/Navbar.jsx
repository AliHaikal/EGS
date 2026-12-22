import React, { useState } from "react";
import { Link, NavLink, useNavigate } from "react-router-dom";
import { CircleHelp, Menu, X } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import NotificationBell from "./NotificationBell";
import GamesMenu from "./GamesMenu";
import SearchBar from "./SearchBar";
import UserMenu from "./UserMenu";
import ThemeToggle from "./ThemeToggle";

export default function Navbar() {
  const { user, isAuthenticated, logout, dashboardRoute } = useAuth();
  const navigate = useNavigate();
  const [open, setOpen] = useState(false);

  const handleLogout = async () => {
    await logout();
    navigate("/login", { replace: true }); // SRS-35
  };

  return (
    <header className="navbar">
      <div className="navbar-inner">
        <Link to="/" className="brand" aria-label="EGS home">
          <span className="brand-badge">EGS</span>
          <span>Esport Gaming System</span>
        </Link>

        <nav className={open ? "nav-links open" : "nav-links"} aria-label="Main navigation" onClick={() => setOpen(false)}>
          <GamesMenu />
          <NavLink to="/tournaments" className="nav-link">Tournaments</NavLink>
          <NavLink to="/teams" className="nav-link">Teams</NavLink>
          <NavLink to="/past-events" className="nav-link">Past events</NavLink>
          <NavLink to="/blog" className="nav-link">Blog</NavLink>
          <NavLink to="/help" className="nav-link nav-help-m">Help</NavLink>
        </nav>

        <div className="nav-tools">
          <SearchBar />
          <ThemeToggle />
          <NavLink to="/help" className="icon-link" aria-label="Help" title="Help"><CircleHelp size={20} /></NavLink>
          {isAuthenticated ? (
            <>
              <NotificationBell />
              <UserMenu user={user} dashboardRoute={dashboardRoute} onLogout={handleLogout} />
            </>
          ) : (
            <>
              <NavLink to="/login" className="nav-link">Login</NavLink>
              <NavLink to="/register" className="btn btn-primary btn-sm">Register</NavLink>
            </>
          )}
          <button type="button" className="nav-toggle" aria-label={open ? "Close menu" : "Open menu"} aria-expanded={open} onClick={() => setOpen(!open)}>
            {open ? <X size={22} /> : <Menu size={22} />}
          </button>
        </div>
      </div>
    </header>
  );
}
